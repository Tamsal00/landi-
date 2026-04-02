import ee

def _multibandToCollection(img):
    """
    Convert an n-band image into an image collection with n images.
    
    Args:
        img (ee.Image): A multiband image.
        
    Returns:
        ee.ImageCollection: A collection where each image is a band of the input image.
    """
    return ee.ImageCollection(
        img.bandNames().map(lambda name: img.select([name]))
    )

def _reduceImage(img, reducer, geometry=None, scale=None, max_pixels=None):
    """
    Create a constant image where each band represents the reduced value of the corresponding band of the input image.
    
    Args:
        img (ee.Image): The input image to calculate reduced values for.
        reducer (ee.Reducer): The reducer to apply to the image, such as ee.Reducer.min().
        geometry (ee.Geometry, optional): The region to generate image statistics over. Defaults to the geometry of the input image.
        scale (ee.Number, optional): The scale to generate image statistics at. Defaults to the nominal scale of the input image.
        max_pixels (ee.Number, optional): Maximum number of pixels used to calculate statistics.
        
    Returns:
        ee.Image: An image with the same number of bands as the input image, where each band is a constant value of the reduced value of the corresponding band of the input image.
    """
    if geometry is None:
        geometry = img.geometry()
    if scale is None:
        scale = img.projection().nominalScale()
    if max_pixels is None:
        max_pixels = 1e12

    # Calculate the reduced image value(s)
    img_reduced_val = img.reduceRegion(
        reducer=reducer,
        geometry=geometry,
        scale=scale,
        maxPixels=max_pixels
    )
    img_reduced = img_reduced_val.toImage(img.bandNames())
    return img_reduced

def _get_image_range(img, geometry=None, scale=None, max_pixels=None):
    """
    Create a constant image where each band represents the range value of the corresponding band of the input image.
    
    Args:
        img (ee.Image): The input image to calculate range values for.
        geometry (ee.Geometry, optional): The region to generate image statistics over.
        scale (ee.Number, optional): The scale to generate image statistics at.
        max_pixels (ee.Number, optional): Maximum number of pixels used to calculate statistics.
        
    Returns:
        ee.Image: An image with the same number of bands as the input image, where each band is a constant value of the range value of the corresponding band of the input image.
    """
    img_max = _reduce_image(img, ee.Reducer.max(), geometry, scale, max_pixels)
    img_min = _reduce_image(img, ee.Reducer.min(), geometry, scale, max_pixels)
    img_range = img_max.subtract(img_min)
    return img_range

def _linearHistogramMatch(target_image, reference_image, geometry=None, scale=None, max_pixels=None):
    """
    Rescale the mean and standard deviation of a target image to match a reference image.
    
    Args:
        target_image (ee.Image): An image to rescale.
        reference_image (ee.Image): An image to rescale towards.
        geometry (ee.Geometry, optional): The region to generate image statistics over.
        scale (ee.Number, optional): The scale to generate image statistics at.
        max_pixels (ee.Number, optional): Maximum number of pixels used to calculate statistics.
        
    Returns:
        ee.Image: A rescaled version of target_image.
    """
    offset_target = _reduce_image(target_image, ee.Reducer.mean(), geometry, scale, max_pixels)
    offset = _reduce_image(reference_image, ee.Reducer.mean(), geometry, scale, max_pixels)
    rescale = _reduce_image(reference_image, ee.Reducer.stdDev(), geometry, scale, max_pixels).divide(
        _reduce_image(target_image, ee.Reducer.stdDev(), geometry, scale, max_pixels)
    )
    rescaled_target = target_image.subtract(offset_target).multiply(rescale).add(offset)
    return rescaled_target

def _isMissing(x):
    """
    Check if an object has a value. Helpful for finding missing arguments.
    
    Args:
        x (object): Any object
        
    Returns:
        bool: True if the object is missing, False if it is not.
    """
    return x is None

def _calculateWeightedIntensity(img, weights):
    """
    Calculate an intensity band from the bands of an image using fixed band weights.
    
    Args:
        img (ee.Image): An image to calculate intensity from.
        weights (ee.List): A list of weights for each band. Length must equal the number of bands in img.
        
    Returns:
        ee.Image: A single band image representing the weighted intensity of the original image.
    """
    # Convert the weights to a multiband constant image. This will allow weights to work whether it is an array or an ee.List
    weight_img = ee.Image.constant(weights)
    weighted_img = img.multiply(weight_img)
    intensity = weighted_img.reduce(ee.Reducer.sum())
    return intensity