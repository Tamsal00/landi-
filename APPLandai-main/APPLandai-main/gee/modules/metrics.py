import ee

# import utils
# from utils import _isMissing, _calculateWeightedIntensity, _multibandToCollection, _reduceImage, _linearHistogramMatch

def bias(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    xbar = ee.Array(
        reference_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    ybar = ee.Array(
        assessment_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    bias = ybar.divide(xbar).multiply(-1).add(1)
    return ee.Dictionary.fromLists(reference_image.bandNames(), bias.toList())


def CC(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    xbar = ee.Image.constant(
        reference_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    ybar = ee.Image.constant(
        assessment_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    a = reference_image.subtract(xbar)
    b = assessment_image.subtract(ybar)
    x1 = ee.Array(
        a.multiply(b).reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    x2 = ee.Array(
        a.pow(2).reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    x3 = ee.Array(
        b.pow(2).reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    cc = x1.divide(x2.multiply(x3).sqrt())
    return ee.Dictionary.fromLists(reference_image.bandNames(), cc.toList())


def CMC(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    xvar = ee.Array(
        reference_image.reduceRegion(
            reducer=ee.Reducer.variance(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    yvar = ee.Array(
        assessment_image.reduceRegion(
            reducer=ee.Reducer.variance(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    xstd = ee.Array(
        reference_image.reduceRegion(
            reducer=ee.Reducer.stdDev(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    ystd = ee.Array(
        assessment_image.reduceRegion(
            reducer=ee.Reducer.stdDev(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    c = xstd.multiply(ystd).multiply(2).divide(xvar.add(yvar))
    return ee.Dictionary.fromLists(reference_image.bandNames(), c.toList())


def CML(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    xbar = ee.Array(
        reference_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    ybar = ee.Array(
        assessment_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    l = xbar.multiply(ybar).multiply(2).divide(xbar.pow(2).add(ybar.pow(2)))
    return ee.Dictionary.fromLists(reference_image.bandNames(), l.toList())


def DIV(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    xVar = ee.Array(
        reference_image.reduceRegion(
            reducer=ee.Reducer.variance(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    yVar = ee.Array(
        assessment_image.reduceRegion(
            reducer=ee.Reducer.variance(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    DIV = yVar.divide(xVar).multiply(-1).add(1)
    return ee.Dictionary.fromLists(reference_image.bandNames(), DIV.toList())


def ERGAS(reference_image, assessment_image, h, l, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    h = ee.Number(h)
    l = ee.Number(l)
    msek = ee.Array(
        MSE(reference_image, assessment_image, geometry, scale, max_pixels).values()
    )
    xbark = ee.Array(
        reference_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values()
    )
    band_error = ee.Number(msek.divide(xbark).toList().reduce(ee.Reducer.mean())).sqrt()
    ergas = band_error.multiply(h.divide(l).multiply(100))
    return ergas


def MSE(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    mse = reference_image.subtract(assessment_image).pow(2).reduceRegion(
        reducer=ee.Reducer.mean(),
        geometry=geometry,
        scale=scale,
        maxPixels=max_pixels
    )
    return mse


def Q(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    cc = ee.Array(CC(reference_image, assessment_image, geometry, scale, max_pixels).values())
    l = ee.Array(CML(reference_image, assessment_image, geometry, scale, max_pixels).values())
    c = ee.Array(CMC(reference_image, assessment_image, geometry, scale, max_pixels).values())
    q = cc.multiply(l).multiply(c)
    return ee.Dictionary.fromLists(reference_image.bandNames(), q.toList())


def RASE(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    if max_pixels is None:
        max_pixels = 1e12

    mean_mse = ee.Number(
        MSE(reference_image, assessment_image, geometry, scale, max_pixels)
        .values()
        .reduce(ee.Reducer.mean())
    )
    xbar = ee.Number(
        reference_image.reduceRegion(
            reducer=ee.Reducer.mean(),
            geometry=geometry,
            scale=scale,
            maxPixels=max_pixels
        ).values().reduce(ee.Reducer.mean())
    )
    rase = mean_mse.sqrt().multiply(ee.Number(100).divide(xbar))
    return rase


def RMSE(reference_image, assessment_image, geometry=None, scale=None, max_pixels=None):
    mse_bands = MSE(reference_image, assessment_image, geometry, scale, max_pixels)
    rmse = ee.Array(mse_bands.values()).sqrt()
    return ee.Dictionary.fromLists(reference_image.bandNames(), rmse.toList())