from . import sharpeners
from . import metrics
from .sharpeners import GS, HPFA, IHS, PCA, SFIM, brovey, simpleMean
from .metrics import bias, CC, CMC, DIV, ERGAS, MSE, Q, RASE, RMSE

import ee

# Assuming sharpeners and metrics modules are available as Python equivalents
# Replace these imports with actual implementations if they exist in your environment
# For example, you may need to adapt the sharpeners and metrics functions from the previous conversion.
# import sharpeners
# import metrics

_methods = {
    "GS": sharpeners.GS,
    "HPFA": sharpeners.HPFA,
    "IHS": sharpeners.IHS,
    "PCA": sharpeners.PCA,
    "SFIM": sharpeners.SFIM,
    "brovey": sharpeners.brovey,
    "simpleMean": sharpeners.simpleMean,
}

_metrics = {
    "MSE": metrics.MSE,
    "RMSE": metrics.RMSE,
    "Q": metrics.Q,
    "bias": metrics.bias,
    "DIV": metrics.DIV,
    "RASE": metrics.RASE,
    "ERGAS": metrics.ERGAS,
    "CC": metrics.CC,
    "CML": metrics.CML,
    "CMC": metrics.CMC,
}


def sharpen(sharpenable, pan, method="SFIM", **kwargs):
    """
    Apply pan-sharpening to an image.

    :param sharpenable: The image with sharpenable bands selected.
    :type sharpenable: ee.Image
    :param pan: The image with only the panchromatic band selected.
    :type pan: ee.Image
    :param method: The sharpening algorithm to use. Use `geeSharp.methods` to get a list of available methods.
    :type method: str
    :param kwargs: Additional arguments. Some algorithms, e.g., Gram-Schmidt, require other args.
    :return: The sharpened image.
    :rtype: ee.Image
    """
    fn = _methods.get(method)
    if fn is None:
        raise ValueError(
            f"Method must be one of {list(_methods.keys())}, not `{method}`."
        )
    return fn(sharpenable, pan, **kwargs)


def quality(original, modified, metric, **kwargs):
    """
    Calculate image quality between an original reference image and a modified (e.g., pan-sharpened) image.

    :param original: The original image to compare against.
    :type original: ee.Image
    :param modified: The modified image to assess.
    :type modified: ee.Image
    :param metric: The quality metric to calculate. Use `geesharp.metrics` to get a list of available metrics.
    :type metric: str
    :param kwargs: Additional optional arguments, such as `geometry`, `scale`, and `maxPixels`.
    :return: A dictionary with band-wise metrics or a number with the image-wise metric.
    :rtype: ee.Dictionary | ee.Number
    """
    fn = _metrics.get(metric)
    if fn is None:
        raise ValueError(
            f"Metric must be one of {list(_metrics.keys())}, not `{metric}`."
        )
    return fn(original, modified, **kwargs)


methods = list(_methods.keys())
metrics_list = list(_metrics.keys())

# Export-like variables for compatibility
exports = {
    "methods": methods,
    "metrics": metrics_list,
    "sharpen": sharpen,
    "quality": quality,
}