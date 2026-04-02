import ee

# Supongamos que ya tienes las funciones auxiliares implementadas en utils.py
from .utils import _isMissing, _calculateWeightedIntensity, _multibandToCollection, _reduceImage, _linearHistogramMatch

def brovey(img, pan, weights=None):
    panProj = pan.projection()
    # Si no se especifican pesos, usar pesos iguales
    if _isMissing(weights):
        bandNum = img.bandNames().length()
        bandWeight = ee.Number(1).divide(bandNum)
        weights = ee.List.repeat(bandWeight, bandNum)

    # Calcular banda de intensidad como suma de las bandas visibles ponderadas
    intensity = _calculateWeightedIntensity(img, weights)
    # Remuestrear la banda de intensidad
    intensitySharp = intensity.resample().reproject(crs=panProj)
    imgBrovey = img.resample('bilinear').reproject(crs=panProj)
    imgBrovey = imgBrovey.divide(intensitySharp).multiply(pan)
    return imgBrovey

def calculateGs(ms, gsList):
    # Obtener los parámetros de reducción que se pasan a través de gsList
    reductionParameters = ee.List(ee.List(gsList).get(0))
    # Desempaquetar los parámetros
    geometry = reductionParameters.get(0)
    scale = reductionParameters.get(1)
    maxPixels = reductionParameters.get(2)
    # Obtener el GS anterior como el último elemento
    previous = ee.Image(ee.List(gsList).get(-1))
    # Calcular el coeficiente g entre MS y el GS anterior
    g = calculateGsCoefficient(ms, previous, geometry, scale, maxPixels)
    gsNew = ms.subtract(g)
    # Devolver la lista con la nueva imagen GS añadida
    return ee.List(gsList).add(gsNew)

def calculateGsCoefficient(ms, gs, geometry=None, scale=None, maxPixels=None):
    imgArray = ee.Image.cat(ms, gs).toArray()
    covarMatrix = imgArray.reduceRegion(
        reducer=ee.Reducer.covariance(),
        geometry=geometry,
        scale=scale,
        maxPixels=maxPixels
    )
    covarArray = ee.Array(covarMatrix.get('array'))
    covar = covarArray.get([0, 1])
    variance = covarArray.get([1, 1])
    g = covar.divide(variance)
    return ee.Image.constant(g)

def GS(img, pan, geometry=None, scale=None, maxPixels=None):
    # Los parámetros pasados a través de iterate deben establecerse explícitamente en None o GEE fallará en la serialización
    if _isMissing(geometry):
        geometry = None
    if _isMissing(scale):
        scale = None
    if _isMissing(maxPixels):
        maxPixels = 1e12

    # Remuestrear bandas multiespectrales a la resolución del pancromático
    img = img.resample('bilinear').reproject(crs=pan.projection(), scale=pan.projection().nominalScale())
    # Calcular panSim como la media de las bandas MS
    panSim = img.reduce(ee.Reducer.mean()).clip(img.geometry())
    # Los parámetros de reducción que se pasarán a calculateGs
    reductionParameters = [geometry, scale, maxPixels]
    # La imagen GS1 es panSim. Incluir los parámetros de reducción aquí es horrible, pero es la única forma de pasarlos a calculateGs mediante iterate.
    gsList = ee.List([reductionParameters, panSim])
    # Convertir las bandas multiespectrales en una colección de imágenes para poder iterar sobre ellas
    msCollection = _multibandToCollection(img)
    # Iterar sobre la colección MS, calculando bandas GS. Recortar para eliminar los parámetros de reducción.
    gsCollection = ee.ImageCollection(ee.List(msCollection.iterate(calculateGs, gsList)).slice(1))
    # Convertir la colección GS en una imagen multibanda
    gsBands = gsCollection.toBands()
    # Ajustar el histograma de la banda pan al pan simulado
    panMatch = _linearHistogramMatch(pan, panSim, geometry, scale, maxPixels)
    # Intercambiar la banda pan ajustada por la primera banda GS
    gsBands = ee.Image.cat(panMatch, gsBands.slice(1))
    # El detalle espacial es la diferencia entre la banda pan ajustada y el pan simulado
    detail = panMatch.subtract(panSim)
    # Convertir las bandas GS en una colección de imágenes para poder mapearlas
    gsBandImages = _multibandToCollection(gsBands)
    # Calcular coeficientes g constantes para cada banda GS
    gCoefficients = gsBandImages.map(lambda x: calculateGsCoefficient(x, panSim, geometry, scale, maxPixels))
    # Mejorar las bandas multiespectrales usando coeficientes g y detalle pan
    sharpBands = img.add(gCoefficients.toBands().slice(1).multiply(detail))
    return sharpBands

def HPFA(img, pan, kernelWidth=None):
    # Calcular ancho de kernel predeterminado siguiendo Gangofner et al 2008
    if _isMissing(kernelWidth):
        panRes = pan.projection().nominalScale()
        msRes = img.projection().nominalScale()
        kernelWidth = ee.Number(msRes.divide(panRes).multiply(2).add(1))
    else:
        # Asegurarse de que sea un ee.Number para que tenga los métodos necesarios
        kernelWidth = ee.Number(kernelWidth)

    # Remuestrear bandas multiespectrales a la resolución pancromática
    img = img.resample('bilinear')
    img = img.reproject(crs=pan.projection())
    pan = pan.resample('bilinear')
    # Calcular valor central del kernel siguiendo Gangofner et al 2008
    centerVal = kernelWidth.pow(2).subtract(1)
    # Obtener el índice del centro del kernel
    center = kernelWidth.divide(2).int()
    # Construir una sola fila del kernel
    kernelRow = ee.List.repeat(-1, kernelWidth)
    # Construir un kernel a partir de filas
    kernel = ee.List.repeat(kernelRow, kernelWidth)
    # Reemplazar la posición central del kernel con el valor central
    kernel = kernel.set(center, ee.List(kernel.get(center)).set(center, centerVal))
    # Usar un kernel normalizado para minimizar distorsión espectral
    kernel = ee.Kernel.fixed(weights=kernel, normalize=True)
    # Usar un filtro de paso alto para extraer detalles espaciales de la banda pan
    panHPF = pan.convolve(kernel)
    # Añadir pan HPF a cada banda multiespectral
    imgHPFA = img.add(panHPF)
    return imgHPFA

def IHS(img, pan):
    panProj = pan.projection()
    # Almacenar nombre de la banda pan
    panBand = pan.bandNames().get(0)
    img = img.resample('bilinear').reproject(crs=panProj)
    imgHsv = img.rgbToHsv()
    # Reemplazar la banda de valor con la banda pan y convertir de nuevo a RGB
    imgRgb = imgHsv.addBands([pan]).select(['hue', 'saturation', panBand]).hsvToRgb().rename(img.bandNames())
    return imgRgb

def PCA(img, pan, substitutePC=None, geometry=None, scale=None, maxPixels=None):
    # Por defecto sustituir el primer PC
    if _isMissing(substitutePC):
        substitutePC = 1
    if _isMissing(maxPixels):
        maxPixels = 1e12

    # Remuestrear la imagen a la resolución pancromática
    img = img.resample('bilinear')
    img = img.reproject(crs=pan.projection())
    # Almacenar nombres de bandas para uso futuro
    bandNames = img.bandNames()
    panBand = pan.bandNames().get(0)
    # Centrar la imagen en la media para permitir un cálculo eficiente de la covarianza
    imgMean = _reduceImage(img, ee.Reducer.mean(), geometry, scale, maxPixels)
    imgCentered = img.subtract(imgMean)
    # Convertir imagen a matriz 1D
    imgArray = imgCentered.toArray()
    # Calcular una matriz de covarianza entre todas las bandas
    covar = imgArray.reduceRegion(
        reducer=ee.Reducer.centeredCovariance(),
        geometry=geometry,
        scale=scale,
        maxPixels=maxPixels
    )
    # Extraer los resultados de la covarianza como una matriz
    covarArray = ee.Array(covar.get('array'))
    # Calcular valores propios y vectores propios
    eigens = covarArray.eigen()
    # Extraer vectores propios (elementos después de los valores propios en cada lista) [7x7]
    eigenVectors = eigens.slice(1, 1)
    # Convertir imagen a matriz 2D
    imgArray2d = imgArray.toArray(1)
    # Construir los nombres de las bandas de componentes principales
    pcSeq = ee.List.sequence(1, bandNames.length())
    pcNames = pcSeq.map(lambda x: ee.String('PC').cat(ee.Number(x).int()))
    principalComponents = (
        ee.Image(eigenVectors)
        .matrixMultiply(imgArray2d)
        .arrayProject([0])
        .arrayFlatten([pcNames])
    )
    # Remodelar la banda pan para que coincida más estrechamente con el PC sustituido
    pan = _linearHistogramMatch(pan, principalComponents.select(substitutePC - 1), geometry, scale, maxPixels)
    # Construir la lista de bandas, intercambiando la banda pan por el PC apropiado
    sharpenBands = pcNames.set(substitutePC - 1, panBand)
    principalComponents = principalComponents.addBands(pan)
    principalComponents = principalComponents.select(sharpenBands)
    # Deshacer la transformación de PC
    reconstructedCentered = (
        ee.Image(eigenVectors)
        .matrixSolve(principalComponents.toArray().toArray(1))
        .arrayProject([0])
        .arrayFlatten([bandNames])
    )
    # Deshacer el centrado en la media
    reconstructed = reconstructedCentered.add(imgMean)
    return reconstructed

def SFIM(img, pan):
    imgScale = img.projection().nominalScale()
    panScale = pan.projection().nominalScale()
    kernelWidth = imgScale.divide(panScale)
    kernel = ee.Kernel.square(radius=kernelWidth.divide(2))
    panSmooth = pan.reduceNeighborhood(
        reducer=ee.Reducer.mean(),
        kernel=kernel,
        tileScale=16,
        bestEffort=True,
        maxPixels=1e23
    )
    img = img.resample('bicubic')
    sharp = img.multiply(pan).divide(panSmooth).reproject(crs=pan.projection())
    return sharp

def simpleMean(img, pan):
    panProj = pan.projection()
    # Remuestrear todas las bandas a la resolución pancromática
    imgSharp = img.resample('bilinear').reproject(crs=panProj)
    # Reemplazar cada banda con la media de esa banda y la banda pan
    imgSharp = imgSharp.add(pan).multiply(0.5)
    return imgSharp