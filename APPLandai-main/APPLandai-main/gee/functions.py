import ee, os, shapefile, tempfile, zipfile, json, random
from .modules import geeSharp
from .modules import metrics
import geemap.colormaps as cm
from .modules.geeSharp import GS, HPFA, IHS, PCA, SFIM, brovey, simpleMean
from .modules.metrics import bias, CC, CMC, DIV, ERGAS, MSE, Q, RASE, RMSE
from django.core.exceptions import ValidationError
from .gee_client import initialize_gee

def maskClouds1(img):
  MAX_CLOUD_PROBABILITY = 70
  clouds = ee.Image(img.get('cloud_mask')).select('probability');
  isNotCloud = clouds.lt(MAX_CLOUD_PROBABILITY)
  return img.updateMask(isNotCloud)

def maskS2clouds(image):
  qa = image.select('QA60')
  #scl = image.select('SCL')

  # Bits 10 and 11 are clouds and cirrus, respectively.
  cloudBitMask = 1 << 10
  cirrusBitMask = 1 << 11

  # Both flags should be set to zero, indicating clear conditions.
  mask = qa.bitwiseAnd(cloudBitMask).eq(0) \
      .And(qa.bitwiseAnd(cirrusBitMask).eq(0))
      #.And(scl.eq(9))

  return image.updateMask(mask).divide(10000).copyProperties(image,['system:time_start'])

def func_ssn(img):
  return img.set('Date', ee.Date(img.get('system:time_start')).format('YYYY-MM-dd'));#FORMAT DATES

def bnrd(image):
  vv = image.select('VV');
  vh = image.select('VH');
  vvmvh = vv.subtract(vh).rename('VV-VH');
  vvdvh = vv.divide(vh).rename('VVdVH');
  vhdvv = vh.divide(vv).rename('VHdVV');
  list = [vvmvh,vvdvh,vhdvv];
  return image.addBands(list);

def evind(imagest,banda):
    evi = imagest.expression(
        '2.5*((N-R)/(N + 6*R -7.5*B + 1))', {
        'N': imagest.select(banda[2]),
        'R': imagest.select(banda[1]),
        'B': imagest.select(banda[0])
        }).float().rename("evi")
    return evi
def laind(imagest,banda):
    evi = evind(imagest,banda)
    lai = evi.expression(
        '3.618*(EVI)-0.118', {
        'EVI': evi.select('evi')
        }).float().rename("lai")
    return lai
def mmrind(imagest,banda):
    mndwi = indndf(imagest,[banda[0],banda[3]],'mndwi')
    ndvi = indndf(imagest,[banda[2],banda[1]],'ndvi')
    image = mndwi.addBands(ndvi)
    mmri = image.normalizedDifference(['mndwi','ndvi']).rename("mmri")
    return mmri
def nddind(imagest,banda):
    ndwi = indndf(imagest,[banda[0],banda[2]],'ndwi')
    ndvi = indndf(imagest,[banda[2],banda[1]],'ndvi')
    image = ndwi.addBands(ndvi)
    nddi = image.normalizedDifference(['ndvi','ndwi']).rename("nddi")
    return nddi
def satvind(imagest,banda):
    satvi = imagest.expression(
        '(SWIR1-R)/((SWIR1 + R + 0.1)*(1.1 - (SWIR2/2)))', {
        'SWIR1': imagest.select(banda[1]),
        'SWIR2': imagest.select(banda[2]),
        'R': imagest.select(banda[0])
        }).float().rename("satvi")
    return satvi
def mcarind(imagest,banda):
    mcari = imagest.expression(
        '((RE-R) - 0.2*(RE-G))*(RE/R)', {
        'RE': imagest.select(banda[2]),
        'R': imagest.select(banda[1]),
        'G': imagest.select(banda[0])
        }).float().rename("mcari")
    return mcari
def gcvind(imagest,banda):
    gcvi = imagest.expression(
            '((NIR/G) - 1)', {
            'NIR': imagest.select(banda[1]),
            'G': imagest.select(banda[0])
            }).float().rename("gcvi")
    return gcvi
def nlind(imagest,banda):
    nli = imagest.expression(
            '((NIR*NIR)-R)/((NIR*NIR)+R)', {
            'NIR': imagest.select(banda[1]),
            'R': imagest.select(banda[0])
            }).float().rename("nli")
    return nli
def savind(imagest,banda):
    savi = imagest.expression(
        '(1.5*(NIR - R))/(NIR + R + 0.5)', {
        'NIR': imagest.select(banda[1]),
        'R': imagest.select(banda[0])
        }).float().rename("savi")
    return savi
def glind(imagest,banda):
    gli = imagest.expression(
        '(2*(G-R-B))/(2*(G+R+B))', {
        'B': imagest.select(banda[0]),
        'R': imagest.select(banda[2]),
        'G': imagest.select(banda[1])
        }).float().rename("gli")
    return gli
def avind(imagest,banda):
    avi = imagest.expression(
        'pow((N*(1-R)*(N-R)),1/3)', {
        'N': imagest.select(banda[1]),
        'R': imagest.select(banda[0])
        }).float().rename("avi")
    return avi
def bsind(imagest,banda):
    bsi = imagest.expression(
        '((SWIR+R)-(NIR+B))/((SWIR+R)+(NIR+B))', {
        'B': imagest.select(banda[0]),
        'R': imagest.select(banda[1]),
        'NIR': imagest.select(banda[2]),
        'SWIR': imagest.select(banda[3])
        }).float().rename("bsi")
    return bsi
def sind(imagest,banda):
    si = imagest.expression(
        'pow(((1-B)*(1-G)*(1-R)),1/3)', {
        'B': imagest.select(banda[0]),
        'G': imagest.select(banda[1]),
        'R': imagest.select(banda[2])
        }).float().rename("si")
    return si
def arvind(imagest,banda):
    arvi = imagest.expression(
        '(NIR-RED-(0.5*(RED-BLUE))) / (NIR+RED-(0.5*(RED-BLUE)))', {
        'BLUE': imagest.select(banda[0]),
        'RED': imagest.select(banda[1]),
        'NIR': imagest.select(banda[2])
        }).float().rename("arvi")
    return arvi
def msavi2nd(imagest,banda):
    msavi2 = imagest.expression(
        '(1/2)*(2*(NIR + 1) - sqrt((2*NIR + 1)**2 - 8*(NIR - RED)))', {
        'RED': imagest.select(banda[0]),
        'NIR': imagest.select(banda[1])
        }).float().rename("msavi2")
    return msavi2
def mtvi2nd(imagest, banda):
    mtvi2 = imagest.expression(
        '1.5*(1.2*(NIR - GREEN) - 2.5*(RED - GREEN))*sqrt((2*NIR + 1)**2 - (6*NIR - 5*sqrt(RED))-0.5)', {
            'GREEN': imagest.select(banda[0]),
            'RED': imagest.select(banda[1]),
            'NIR': imagest.select(banda[2])
        }).float().rename("mtvi2")    
    return mtvi2
def tgind(imagest, banda):
    tgi = imagest.expression(
        '((120*(RED - BLUE)) - (190*(RED - GREEN))) / 2', {
            'BLUE': imagest.select(banda[0]),
            'GREEN': imagest.select(banda[1]),
            'RED': imagest.select(banda[2])
        }).float().rename("tgi")    
    return tgi
def varind(imagest, banda):
    vari = imagest.expression(
        '(GREEN - RED) / (GREEN + RED - BLUE)', {
            'BLUE': imagest.select(banda[0]),
            'GREEN': imagest.select(banda[1]),
            'RED': imagest.select(banda[2])
        }).float().rename("vari")    
    return vari
def indndf(imagest,banda,name):
    indicend = imagest.normalizedDifference([banda[0],banda[1]]).rename(name)
    return indicend
def tcsentinel(imagest):
    # Define los coeficientes para la transformación Tasseled Cap 
    coefficients = ee.Array([
              [0.2569,0.2934,0.302,0.3099,0.374,0.418,0.358,0.3834,0.0896,0.078],
              [-0.2818,-0.302,-0.4283,-0.2959,0.1602,0.3127,0.3138,0.4261,-0.1341,-0.2538],
              [0.1763,0.1615,0.0486,0.017,0.0223,0.0219,-0.0755,-0.091,-0.7701,-0.5293]]);
    # Convierte la imagen a un array 1D 
    arrayImage1D = imagest.select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').toArray();
    # Convierte el array 1D a un array 2D 
    arrayImage2D = arrayImage1D.toArray(1);
    # Aplica la transformación Tasseled Cap 
    componentsImage = ee.Image(coefficients).matrixMultiply(arrayImage2D).arrayProject([0]).arrayFlatten([['brightness', 'greenness', 'wetness']]);
    return componentsImage
def tcplanet(imagest):
    # Define los coeficientes para la transformación Tasseled Cap 
    coefficients = ee.Array([
        [0.332,0.603,0.675,0.262],
        [-0.283,-0.66,0.577,0.388],
        [-0.899,0.428,0.076,-0.041]]);
    # Convierte la imagen a un array 1D 
    arrayImage1D = imagest.select('B2','B3','B4','B5').toArray();
    # Convierte el array 1D a un array 2D 
    arrayImage2D = arrayImage1D.toArray(1);
    # Aplica la transformación Tasseled Cap 
    componentsImage = ee.Image(coefficients).matrixMultiply(arrayImage2D).arrayProject([0]).arrayFlatten([['brightness', 'greenness', 'wetness']]);
    return componentsImage
def tcfusion(imagest):
    # Define los coeficientes para la transformación Tasseled Cap 
    coefficients = ee.Array([
          [0.2569,0.2934,0.302,0.374,0.358,0.0896,0.078],
          [-0.2818,-0.302,-0.4283,0.1602,0.3138,-0.1341,-0.2538],
          [0.1763,0.1615,0.0486,0.0223,-0.0755,-0.7701,-0.5293]]);
    # Convierte la imagen a un array 1D 
    arrayImage1D = imagest.select('B2','B3','B4','B6','B8','B11','B12').toArray();
    # Convierte el array 1D a un array 2D 
    arrayImage2D = arrayImage1D.toArray(1);
    # Aplica la transformación Tasseled Cap 
    componentsImage = ee.Image(coefficients).matrixMultiply(arrayImage2D).arrayProject([0]).arrayFlatten([['brightness', 'greenness', 'wetness']]);
    return componentsImage

def tclandsat(imagest):
    # Define los coeficientes para la transformación Tasseled Cap 
    coefficients = ee.Array([
          [0.3029, 0.2786, 0.4733, 0.5599, 0.508, 0.1872],
          [-0.2941, -0.243, -0.5424, 0.7276, 0.0713, -0.1608],
          [0.1511, 0.1973, 0.3283, 0.3407, -0.7117, -0.4559]]);
    # Convierte la imagen a un array 1D 
    arrayImage1D = imagest.select('B2','B3','B4','B5','B6','B7').toArray();
    # Convierte el array 1D a un array 2D 
    arrayImage2D = arrayImage1D.toArray(1);
    # Aplica la transformación Tasseled Cap 
    componentsImage = ee.Image(coefficients).matrixMultiply(arrayImage2D).arrayProject([0]).arrayFlatten([['brightness', 'greenness', 'wetness']]);
    return componentsImage

def RefinedLee(img):
    weights3 = ee.List.repeat(ee.List.repeat(1,3),3);
    kernel3 = ee.Kernel.fixed(3,3, weights3, 1, 1, False);
    mean3 = img.reduceNeighborhood(ee.Reducer.mean(), kernel3);
    variance3 = img.reduceNeighborhood(ee.Reducer.variance(), kernel3);
    sample_weights = ee.List([[0,0,0,0,0,0,0], [0,1,0,1,0,1,0],[0,0,0,0,0,0,0], [0,1,0,1,0,1,0], [0,0,0,0,0,0,0], [0,1,0,1,0,1,0],[0,0,0,0,0,0,0]]);
    sample_kernel = ee.Kernel.fixed(7,7, sample_weights, 3,3, False);
    sample_mean = mean3.neighborhoodToBands(sample_kernel);
    sample_var = variance3.neighborhoodToBands(sample_kernel);
    gradients = sample_mean.select(1).subtract(sample_mean.select(7)).abs();
    gradients = gradients.addBands(sample_mean.select(6).subtract(sample_mean.select(2)).abs());
    gradients = gradients.addBands(sample_mean.select(3).subtract(sample_mean.select(5)).abs());
    gradients = gradients.addBands(sample_mean.select(0).subtract(sample_mean.select(8)).abs());
    max_gradient = gradients.reduce(ee.Reducer.max());
    gradmask = gradients.eq(max_gradient);
    gradmask = gradmask.addBands(gradmask);

    directions = sample_mean.select(1).subtract(sample_mean.select(4)).gt(sample_mean.select(4).subtract(sample_mean.select(7))).multiply(1);
    directions = directions.addBands(sample_mean.select(6).subtract(sample_mean.select(4)).gt(sample_mean.select(4).subtract(sample_mean.select(2))).multiply(2));
    directions = directions.addBands(sample_mean.select(3).subtract(sample_mean.select(4)).gt(sample_mean.select(4).subtract(sample_mean.select(5))).multiply(3));
    directions = directions.addBands(sample_mean.select(0).subtract(sample_mean.select(4)).gt(sample_mean.select(4).subtract(sample_mean.select(8))).multiply(4));
    directions = directions.addBands(directions.select(0).Not().multiply(5))
    directions = directions.addBands(directions.select(1).Not().multiply(6));
    directions = directions.addBands(directions.select(2).Not().multiply(7));
    directions = directions.addBands(directions.select(3).Not().multiply(8));
    directions = directions.updateMask(gradmask);
    directions = directions.reduce(ee.Reducer.sum());
    sample_stats = sample_var.divide(sample_mean.multiply(sample_mean));
    sigmaV = sample_stats.toArray().arraySort().arraySlice(0,0,5).arrayReduce(ee.Reducer.mean(), [0]);
    rect_weights = ee.List.repeat(ee.List.repeat(0,7),3).cat(ee.List.repeat(ee.List.repeat(1,7),4));
    diag_weights = ee.List([[1,0,0,0,0,0,0], [1,1,0,0,0,0,0], [1,1,1,0,0,0,0],[1,1,1,1,0,0,0], [1,1,1,1,1,0,0], [1,1,1,1,1,1,0], [1,1,1,1,1,1,1]]);
    rect_kernel = ee.Kernel.fixed(7,7, rect_weights, 3, 3, False);
    diag_kernel = ee.Kernel.fixed(7,7, diag_weights, 3, 3, False);
    dir_mean = img.reduceNeighborhood(ee.Reducer.mean(), rect_kernel).updateMask(directions.eq(1));
    dir_var = img.reduceNeighborhood(ee.Reducer.variance(), rect_kernel).updateMask(directions.eq(1));
    dir_mean = dir_mean.addBands(img.reduceNeighborhood(ee.Reducer.mean(), diag_kernel).updateMask(directions.eq(2)));
    dir_var = dir_var.addBands(img.reduceNeighborhood(ee.Reducer.variance(), diag_kernel).updateMask(directions.eq(2)));

    for i in range(1, 4):
      dir_mean = dir_mean.addBands(img.reduceNeighborhood(ee.Reducer.mean(), rect_kernel.rotate(i)).updateMask(directions.eq(2*i+1)));
      dir_var = dir_var.addBands(img.reduceNeighborhood(ee.Reducer.variance(), rect_kernel.rotate(i)).updateMask(directions.eq(2*i+1)));
      dir_mean = dir_mean.addBands(img.reduceNeighborhood(ee.Reducer.mean(), diag_kernel.rotate(i)).updateMask(directions.eq(2*i+2)));
      dir_var = dir_var.addBands(img.reduceNeighborhood(ee.Reducer.variance(), diag_kernel.rotate(i)).updateMask(directions.eq(2*i+2)));

    dir_mean = dir_mean.reduce(ee.Reducer.sum());
    dir_var = dir_var.reduce(ee.Reducer.sum());

    varX = dir_var.subtract(dir_mean.multiply(dir_mean).multiply(sigmaV)).divide(sigmaV.add(1.0));
    b = varX.divide(dir_var);
    result = dir_mean.add(b.multiply(img.subtract(dir_mean)));
    result = result.arrayGet(0);
    return(result);

def toNatural(img):
    return ee.Image(10.0).pow(img.select(0).divide(10.0));

def toDB(img):
    return ee.Image(img).log10().multiply(10.0);

def radar(aoi,fecha1, fecha2,bands,typem):
    try:
        collectionVV = ee.ImageCollection('COPERNICUS/S1_GRD') \
                              .filter(ee.Filter.eq('instrumentMode', 'IW')) \
                              .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV')) \
                              .filter(ee.Filter.eq('orbitProperties_pass', 'DESCENDING')) \
                              .filterMetadata('resolution_meters', 'equals' , 10) \
                              .filterBounds(aoi) \
                              .filterDate(ee.Date(fecha1), ee.Date(fecha2)).select('VV')
        # Define una colección de imágenes SAR con polarización VH 
        collectionVH = ee.ImageCollection('COPERNICUS/S1_GRD') \
                              .filter(ee.Filter.eq('instrumentMode', 'IW')) \
                              .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH')) \
                              .filter(ee.Filter.eq('orbitProperties_pass', 'DESCENDING')) \
                              .filterMetadata('resolution_meters', 'equals' , 10) \
                              .filterBounds(aoi) \
                              .filterDate(ee.Date(fecha1), ee.Date(fecha2)).select('VH')
        # Define la colección de imágenes SAR con polarización VH y VV 
        S1 =  ee.ImageCollection('COPERNICUS/S1_GRD') \
                              .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))\
                              .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))\
                              .filter(ee.Filter.eq('orbitProperties_pass', 'DESCENDING'))\
                              .filter(ee.Filter.eq('instrumentMode', 'IW'))\
                              .filterBounds(aoi)\
                              .filterDate(fecha1, fecha2);\
        numimg = S1.size().getInfo()
        print("Numero imágenes seleccionadas: "+str(numimg))
        S1 = S1.map(bnrd);
        if(typem == 1):
            S1 = S1.mosaic()
        else:
            S1 = S1.mode()
        # Crea una imagen mosaico de 'S1' y selecciona la banda 'VV' 
        SARVV = S1.select('VV') 
        # Crea una imagen mosaico de 'S1' y selecciona la banda 'VH' 
        SARVH = S1.select('VH') 
        # Crea una imagen mosaico de 'S1' y selecciona la banda 'VV-VH' 
        SARdf = S1.select('VV-VH')
        # Crea una imagen mosaico de 'S1' y selecciona la banda 'VVdVH' 
        SARrt = S1.select('VVdVH')
        # Crea una imagen mosaico de 'S1' y selecciona la banda 'VHdVV' 
        SARrt2 = S1.select('VHdVV')

        # Define el radio de suavizado
        SMOOTHING_RADIUS = 50
        # Aplica un suavizado focal a SARVV 
        SARVV_filtered = SARVV.focal_mean(SMOOTHING_RADIUS, 'circle', 'meters')
        # Aplica un suavizado focal a SARVH 
        SARVH_filtered = SARVH.focal_mean(SMOOTHING_RADIUS, 'circle', 'meters')
        # Aplica un suavizado focal a SARdf 
        SARdf_filtered = SARdf.focal_mean(SMOOTHING_RADIUS, 'circle', 'meters')
        # Aplica un suavizado focal a SARrt 
        SARrt_filtered = SARrt.focal_mean(SMOOTHING_RADIUS, 'circle', 'meters')
        # Aplica un suavizado focal a SARrt2 
        SARrt2_filtered = SARrt2.focal_mean(SMOOTHING_RADIUS, 'circle', 'meters')
        # Recorta SARVV suavizado al área de interés
        SARVV_filtered_clip = SARVV_filtered.clip(aoi)
        # Recorta SARVH suavizado al área de interés
        SARVH_filtered_clip = SARVH_filtered.clip(aoi)
        # Recorta SARdf suavizado al área de interés
        SARdf_filtered_clip = SARdf_filtered.clip(aoi)
        # Recorta SARrt suavizado al área de interés
        SARrt_filtered_clip = SARrt_filtered.clip(aoi)
        # Recorta SARrt2 suavizado al área de interés
        SARrt2_filtered_clip = SARrt2_filtered.clip(aoi)

        # Combina las imágenes SAR suavizadas y recortadas 
        radarsar = SARVV_filtered_clip.addBands(SARVH_filtered_clip).addBands(SARdf_filtered_clip).addBands(SARrt_filtered_clip).addBands(SARrt2_filtered_clip)
        bandsf = ['VH','VV']+bands
        imagen_zb = radarsar.select(bandsf)
        return [imagen_zb, numimg]
    except Exception as e:
        raise ValidationError(f"Error al obtener la imagen de Radar: {str(e)}")

def gimagest(aoi,fecha1, fecha2,bands,op):
    try:
        imagest = None
        if(op==3):
            MAX_CLOUD_PROBABILITY = 70
            imagest = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(ee.Date(fecha1), ee.Date(fecha2)).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE',MAX_CLOUD_PROBABILITY)).filterBounds(aoi).map(maskS2clouds)
            datasets2s2 = imagest.map(func_ssn)
            s2Clouds = ee.ImageCollection('COPERNICUS/S2_CLOUD_PROBABILITY')
            criteria = ee.Filter.And(ee.Filter.bounds(aoi), ee.Filter.date(fecha1, fecha2))
            s2Clouds = s2Clouds.filter(criteria)
            s2SrWithCloudMask = ee.Join.saveFirst('cloud_mask').apply(**{
            'primary': datasets2s2,
            'secondary': s2Clouds,
            'condition': ee.Filter.equals(**{'leftField': 'system:index', 'rightField': 'system:index'})
            })
            s2CloudMasked = ee.ImageCollection(s2SrWithCloudMask).map(maskClouds1)#.median()
            print("Numero imágenes seleccionadas: "+str(s2CloudMasked.size().getInfo()))
            imagest = s2CloudMasked.median().select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi)
        elif(op==4):
            MAX_CLOUD_PROBABILITY = 70
            imagest = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(ee.Date(fecha1), ee.Date(fecha2)).filterBounds(aoi)#.map(maskS2clouds)
            cloudProbability = ee.ImageCollection('COPERNICUS/S2_CLOUD_PROBABILITY').filterDate(fecha1, fecha2).filterBounds(aoi)       
            def addCloudProbability(image):
                cp = cloudProbability.filter(ee.Filter.equals('system:index', image.get('system:index'))).first().select('probability')
                return image.addBands(cp)
            collectionWithCloudProbability = imagest.map(addCloudProbability);
            def maskClouds(image):
                clouds = image.select('probability').gt(MAX_CLOUD_PROBABILITY);
                mask = clouds.Not();
                return image.updateMask(mask)        
            collectionCloudFree = collectionWithCloudProbability.map(maskClouds);
            print("Numero imágenes seleccionadas: "+str(collectionCloudFree.size().getInfo()))
            imagest = collectionCloudFree.median().select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi);
        elif(op==5):
            imagest = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(ee.Date(fecha1), ee.Date(fecha2)).filterBounds(aoi)#.map(maskS2clouds)
            csPlus = ee.ImageCollection('GOOGLE/CLOUD_SCORE_PLUS/V1/S2_HARMONIZED');
            QA_BAND = 'cs_cdf';
            CLEAR_THRESHOLD = 0.8;
            def maskqa(img):
                return img.updateMask(img.select(QA_BAND).gte(CLEAR_THRESHOLD))
            composite = imagest.linkCollection(csPlus, [QA_BAND]).map(maskqa)
            print("Numero imágenes seleccionadas: "+str(composite.size().getInfo()))
            imagest = composite.median().select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi);
        # print(imagest.getInfo())
        # imagest = normalize(imagest,aoi)

        #Definicion de Indices
        ndvi = indndf(imagest, ['B8','B4'],'ndvi')
        mndwi = indndf(imagest, ['B3','B11'],'mndwi')
        ndbi = indndf(imagest, ['B11','B8'],'ndbi')
        ndmir = indndf(imagest, ['B11','B12'],'ndmir')
        ndrb = indndf(imagest, ['B4','B2'],'ndrb')
        pri = indndf(imagest, ['B2','B3'],'pri')
        ndsi = indndf(imagest, ['B3','B11'],'ndsi')
        ndgb = indndf(imagest, ['B3','B2'],'ndgb')
        bai = indndf(imagest, ['B8','B11'],'bai')
        gndvi = indndf(imagest, ['B8','B3'],'gndvi')
        nbr = indndf(imagest, ['B8','B12'],'nbr')
        ndmi = indndf(imagest, ['B8','B11'],'ndmi')
        ndwi = indndf(imagest, ['B3','B8'],'ndwi')
        ndgi = indndf(imagest, ['B3','B4'],'ndgi')
        evi = evind(imagest,['B2','B8','B4'])
        lai = laind(imagest,['B2','B8','B4'])
        satvi = satvind(imagest,['B4','B11','B12'])
        gcvi = gcvind(imagest,['B3','B8'])
        savi = savind(imagest,['B4','B8'])
        gli = glind(imagest,['B2','B3','B4'])
        mcari = mcarind(imagest,['B3','B4','B6'])
        mmri = mmrind(imagest,['B3','B4','B8','B11'])
        nddi = nddind(imagest,['B3','B4','B8'])
        nli = nlind(imagest,['B4','B8'])
        avi = avind(imagest,['B4','B8'])
        bsi = bsind(imagest,['B2','B4','B8','B11'])
        si = sind(imagest,['B2','B3','B4'])
        arvi = arvind(imagest,['B2','B4','B8'])

        imagen_ind =ndvi.addBands(mndwi).addBands(ndbi).addBands(ndmir).addBands(ndrb).addBands(pri).addBands(ndsi).addBands(ndgb).addBands(bai).addBands(gndvi).addBands(nbr).addBands(ndmi).addBands(ndwi).addBands(ndgi).addBands(evi).addBands(lai).addBands(satvi).addBands(gcvi).addBands(savi).addBands(gli).addBands(mcari).addBands(mmri).addBands(nddi).addBands(nli).addBands(avi).addBands(bsi).addBands(si).addBands(arvi)
        
        #DEM - STRM
        dataset_dem = ee.Image('USGS/SRTMGL1_003').clip(aoi);
        elevation = dataset_dem.select('elevation');
        slope = ee.Terrain.slope(elevation);

        ##COMPONENTES PRINCIPALES
        componentsImage = tcsentinel(imagest)

        #RADAR
        bandsrd = ['VV-VH','VVdVH','VHdVV']
        imgradar = radar(aoi,fecha1, fecha2,bandsrd,1)

        #Texturas
        # Escala y convierte a byte la banda NIR 
        nir = imagest.select('B8').unitScale(0, 1).multiply(255).byte(); # Escala y convierte a byte la banda NIR 
        square = ee.Kernel.square(1); # Define un kernel cuadrado para texturas
        # Calcula las texturas GLCM en la banda NIR
        glcm = nir.glcmTexture(1,square); 
        # Selecciona las métricas GLCM relevantes 
        btextura = glcm.select('B8_contrast','B8_corr','B8_dent','B8_dvar','B8_diss','B8_ent','B8_asm','B8_var','B8_savg','B8_svar','B8_sent')
        
        # #NICFI
        # nicfi = ee.ImageCollection('projects/planet-nicfi/assets/basemaps/americas').filter(ee.Filter.date(fecha1,fecha2)).filterBounds(aoi);
        # imagencf = nicfi.median().clip(aoi).float()
        #Stack datos de radar, ndvi, evi, imagen nicfi y cortada al area de interes.
        # imagen_radar = radarsar.addBands(elevation).addBands(slope).clip(aoi) #elevation.addBands(slope).clip(aoi) #radarsar.addBands(elevation).addBands(slope).clip(aoi)
        imagen_zbrf = imagest.select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi)
        if imgradar[1] == 0:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura)
        else:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura).addBands(imgradar[0])
        bandsf = ['B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12']+bands
        imagen_zb = imagen_zb.select(bandsf)
        return imagen_zb
    except Exception as e:
        raise ValidationError(f"Error al obtener la imagen Sentinel: {str(e)}")

def apply_scale_factors(image):
    opticalBands = image.select("SR_B.").multiply(0.0000275).add(-0.2)
    thermalBands = image.select("ST_B.*").multiply(0.00341802).add(149.0)
    return image.addBands(opticalBands, None, True).addBands(thermalBands, None, True)

def maskL8sr(image):
  # Bits 3 y 5 representan sombra de nubes y nubes, respectivamente.
    cloudShadowBitMask = 1 << 3
    cloudsBitMask = 1 << 5

  # Obtener la banda pixel QA.
    qa = image.select('pixel_qa')

  # Obtener la banda pixel QA.
    mask = qa.bitwiseAnd(cloudShadowBitMask).eq(0) \
      .And(qa.bitwiseAnd(cloudsBitMask).eq(0))

  # Devolver la imagen enmascarada, escalada a reflectancia, sin las bandas QA.
    return image.updateMask(mask).divide(1).clip(aoi).copyProperties(image, ["system:time_start"])

# Define a collection filter by date, bounds, and quality.
def colFilter(col, roi, start_date, end_date):
    return col.filterBounds(roi).filterDate(start_date, end_date)

# Function to get and rename bands of interest from OLI.
def renameOli(img):
    return img.select(
        ["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B6", "SR_B7"],
        ["B2", "B3", "B4", "B5", "B6", "B7"],
    )

# Function to get and rename bands of interest from ETM+.
def renameEtm(img):
    return img.select(
        ["SR_B1", "SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7"],
        ["B2", "B3", "B4", "B5", "B6", "B7"],
    )

def fmask(image):
    # see https://developers.google.com/earth-engine/datasets/catalog/LANDSAT_LC09_C02_T1_L2
    # Bit 0 - Fill
    # Bit 1 - Dilated Cloud
    # Bit 2 - Cirrus
    # Bit 3 - Cloud
    # Bit 4 - Cloud Shadow
    qaMask = image.select("QA_PIXEL").bitwiseAnd(int("11111", 2)).eq(0)

    # Apply the scaling factors to the appropriate bands.
    opticalBands = image.select("SR_B.").multiply(0.0000275).add(-0.2)

    # Replace the original bands with the scaled ones and apply the masks.
    return image.addBands(opticalBands, None, True).updateMask(qaMask)

# Define function to prepare OLI images.
def prepOli(img):
    orig = img
    apply_fmask = True
    if apply_fmask:
        img = fmask(img)
    else:
        img = img.select("SR_B.").multiply(0.0000275).add(-0.2)
    img = renameOli(img)
    return ee.Image(img.copyProperties(orig, orig.propertyNames())).resample("bicubic")

# Define function to prepare ETM+ images.
def prepEtm(img):
    orig = img
    apply_fmask = True
    if apply_fmask:
        img = fmask(img)
    else:
        img = img.select("SR_B.").multiply(0.0000275).add(-0.2)
    img = renameEtm(img)
    return ee.Image(img.copyProperties(orig, orig.propertyNames())).resample("bicubic")

def gimagelt(aoi,fecha1, fecha2,bands,typem):
    try:
        # Get Landsat surface reflectance collections for OLI, ETM+ and TM sensors.
        LC09col = ee.ImageCollection("LANDSAT/LC09/C02/T1_L2")
        LC08col = ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        LE07col = ee.ImageCollection("LANDSAT/LE07/C02/T1_L2")
        LT05col = ee.ImageCollection("LANDSAT/LT05/C02/T1_L2")
        LT04col = ee.ImageCollection("LANDSAT/LT04/C02/T1_L2")

        startDate = ee.Date(fecha1)
        endDate = ee.Date(fecha2)

        # Filter collections and prepare them for merging.
        LC09coly = colFilter(LC09col, aoi, startDate, endDate).map(prepOli)
        LC08coly = colFilter(LC08col, aoi, startDate, endDate).map(prepOli)
        LE07coly = colFilter(LE07col, aoi, startDate, endDate).map(prepEtm)
        LT05coly = colFilter(LT05col, aoi, startDate, endDate).map(prepEtm)
        LT04coly = colFilter(LT04col, aoi, startDate, endDate).map(prepEtm)

        # Merge the collections.
        col = LC09coly.merge(LC08coly).merge(LE07coly).merge(LT05coly).merge(LT04coly)
        print("Numero imágenes seleccionadas: "+str(col.size().getInfo()))
        if(typem == 1):
            monthImg = col.median().clip(aoi)
        else:
            monthImg = col.mode().clip(aoi)
        nBands = monthImg.bandNames().size()
        bandNames = ee.List(["B2", "B3", "B4", "B5", "B6", "B7", "pixel_qa"])
        fillerValues = ee.List.repeat(0, bandNames.size())
        dummyImg = ee.Image.constant(fillerValues).rename(bandNames).selfMask().int16()

        # monthImg = ee.Image(ee.Algorithms.If(nBands, monthImg, dummyImg))
        imagest = monthImg.set(
                {
                    "system:time_start": startDate.millis(),
                    "nBands": nBands,
                    "system:date": ee.Date(startDate),
                }
            )
        #Definicion de Indices
        ndvi = indndf(imagest, ['B5','B4'],'ndvi')
        mndwi = indndf(imagest, ['B3','B6'],'mndwi')
        ndbi = indndf(imagest, ['B6','B5'],'ndbi')
        ndmir = indndf(imagest, ['B4','B7'],'ndmir')
        ndrb = indndf(imagest, ['B4','B2'],'ndrb')
        pri = indndf(imagest, ['B2','B3'],'pri')
        ndsi = indndf(imagest, ['B3','B6'],'ndsi')
        ndgb = indndf(imagest, ['B3','B2'],'ndgb')
        bai = indndf(imagest, ['B5','B6'],'bai')
        gndvi = indndf(imagest, ['B5','B3'],'gndvi')
        nbr = indndf(imagest, ['B5','B7'],'nbr')
        ndmi = indndf(imagest, ['B5','B6'],'ndmi')
        ndwi = indndf(imagest, ['B3','B5'],'ndwi')
        ndgi = indndf(imagest, ['B3','B4'],'ndgi')
        evi = evind(imagest,['B2','B5','B4'])
        lai = laind(imagest,['B2','B5','B4'])
        satvi = satvind(imagest,['B4','B6','B7'])
        gcvi = gcvind(imagest,['B3','B5'])
        savi = savind(imagest,['B4','B5'])
        gli = glind(imagest,['B2','B3','B4'])
        mcari = mcarind(imagest,['B3','B4','B5'])
        mmri = mmrind(imagest,['B3','B4','B5','B6'])
        nddi = nddind(imagest,['B3','B4','B5'])
        nli = nlind(imagest,['B4','B5'])
        avi = avind(imagest,['B4','B5'])
        bsi = bsind(imagest,['B2','B4','B5','B6'])
        si = sind(imagest,['B2','B3','B4'])
        arvi = arvind(imagest,['B2','B4','B5'])

        imagen_ind =ndvi.addBands(mndwi).addBands(ndbi).addBands(ndmir).addBands(ndrb).addBands(pri).addBands(ndsi).addBands(ndgb).addBands(bai).addBands(gndvi).addBands(nbr).addBands(ndmi).addBands(ndwi).addBands(ndgi).addBands(evi).addBands(lai).addBands(satvi).addBands(gcvi).addBands(savi).addBands(gli).addBands(mcari).addBands(mmri).addBands(nddi).addBands(nli).addBands(avi).addBands(bsi).addBands(si).addBands(arvi)
        
        #DEM - STRM
        dataset_dem = ee.Image('USGS/SRTMGL1_003').clip(aoi);
        elevation = dataset_dem.select('elevation');
        slope = ee.Terrain.slope(elevation);

        ##COMPONENTES PRINCIPALES
        componentsImage = tclandsat(imagest)

        #RADAR
        bandsrd = ['VV-VH','VVdVH','VHdVV']
        imgradar = radar(aoi,fecha1, fecha2,bandsrd,1)

        #Texturas
        # Escala y convierte a byte la banda NIR 
        nir = imagest.select('B5').unitScale(0, 1).multiply(255).byte(); # Escala y convierte a byte la banda NIR 
        square = ee.Kernel.square(1); # Define un kernel cuadrado para texturas
        # Calcula las texturas GLCM en la banda NIR
        glcm = nir.glcmTexture(1,square); 
        # Selecciona las métricas GLCM relevantes 
        btextura = glcm.select('B5_contrast','B5_corr','B5_dent','B5_dvar','B5_diss','B5_ent','B5_asm','B5_var','B5_savg','B5_svar','B5_sent')
        
        # #NICFI
        # nicfi = ee.ImageCollection('projects/planet-nicfi/assets/basemaps/americas').filter(ee.Filter.date(fecha1,fecha2)).filterBounds(aoi);
        # imagencf = nicfi.median().clip(aoi).float()
        #Stack datos de radar, ndvi, evi, imagen nicfi y cortada al area de interes.
        # imagen_radar = radarsar.addBands(elevation).addBands(slope).clip(aoi) #elevation.addBands(slope).clip(aoi) #radarsar.addBands(elevation).addBands(slope).clip(aoi)
        imagen_zbrf = imagest.select('B2','B3','B4','B5','B6','B7').clip(aoi)
        if imgradar[1] == 0:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura)
        else:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura).addBands(imgradar[0])
        bandsf = ['B2','B3','B4','B5','B6','B7'] + bands
        imagen_zb = imagen_zb.select(bandsf)
        return imagen_zb
    except Exception as e:
        raise ValidationError(f"Error al obtener la imagen Landsat: {str(e)}")

def imagepl(aoi,fecha1,fecha2,bands,typem):
    try:
        # Carga imágenes NICFI filtradas por fecha y área de interés 
        nicfi = ee.ImageCollection('projects/planet-nicfi/assets/basemaps/americas').filter(ee.Filter.date(fecha1,fecha2)).filterBounds(aoi);
        print("Numero imágenes seleccionadas: "+str(nicfi.size().getInfo()))
        # Calcula la mediana de las imágenes NICFI y la recorta al área de interés 
        if typem==1:
            imagest = nicfi.median().clip(aoi).float().rename(['B2','B3','B4','B5'])
        else:
            imagest = nicfi.mode().clip(aoi).float().rename(['B2','B3','B4','B5'])

        #Definicion de Indices
        ndvi = indndf(imagest, ['B5','B4'],'ndvi')
        ndrb = indndf(imagest, ['B4','B2'],'ndrb')
        pri = indndf(imagest, ['B2','B3'],'pri')
        ndgb = indndf(imagest, ['B3','B2'],'ndgb')
        gndvi = indndf(imagest, ['B5','B3'],'gndvi')
        ndwi = indndf(imagest, ['B3','B5'],'ndwi')
        ndgi = indndf(imagest, ['B3','B4'],'ndgi')
        evi = evind(imagest,['B2','B5','B4'])
        lai = laind(imagest,['B2','B5','B4'])
        gcvi = gcvind(imagest,['B3','B5'])
        savi = savind(imagest,['B4','B5'])
        gli = glind(imagest,['B2','B3','B4'])
        mcari = mcarind(imagest,['B3','B4','B5'])
        nddi = nddind(imagest,['B3','B4','B5'])
        nli = nlind(imagest,['B4','B5'])
        avi = avind(imagest,['B4','B5'])
        si = sind(imagest,['B2','B3','B4'])
        arvi = arvind(imagest,['B2','B4','B5'])
        msavi2 = msavi2nd(imagest,['B4','B5'])
        mtvi2 = mtvi2nd(imagest,['B3','B4','B5'])
        tgi = tgind(imagest,['B2','B3','B4'])
        vari = varind(imagest,['B2','B3','B4'])

        imagen_ind =ndvi.addBands(ndrb).addBands(pri).addBands(ndgb).addBands(gndvi).addBands(ndwi).addBands(ndgi).addBands(evi).addBands(lai).addBands(gcvi).addBands(savi).addBands(gli).addBands(mcari).addBands(nddi).addBands(nli).addBands(avi).addBands(si).addBands(arvi)
        
        #DEM - STRM
        dataset_dem = ee.Image('USGS/SRTMGL1_003').clip(aoi);
        elevation = dataset_dem.select('elevation');
        slope = ee.Terrain.slope(elevation);

        ##COMPONENTES PRINCIPALES
        componentsImage = tcplanet(imagest)

        #RADAR
        bandsrd = ['VV-VH','VVdVH','VHdVV']
        imgradar = radar(aoi,fecha1, fecha2,bandsrd,1)

        #Texturas
        # Escala y convierte a byte la banda NIR 
        nir = imagest.select('B5').unitScale(0, 255).multiply(255).byte(); # Escala y convierte a byte la banda NIR 
        square = ee.Kernel.square(1); # Define un kernel cuadrado para texturas
        # Calcula las texturas GLCM en la banda NIR
        glcm = nir.glcmTexture(1,square); 
        # Selecciona las métricas GLCM relevantes 
        btextura = glcm.select('B5_contrast','B5_corr','B5_dent','B5_dvar','B5_diss','B5_ent','B5_asm','B5_var','B5_savg','B5_svar','B5_sent')
        
        # #NICFI
        # nicfi = ee.ImageCollection('projects/planet-nicfi/assets/basemaps/americas').filter(ee.Filter.date(fecha1,fecha2)).filterBounds(aoi);
        # imagencf = nicfi.median().clip(aoi).float()
        #Stack datos de radar, ndvi, evi, imagen nicfi y cortada al area de interes.
        # imagen_radar = radarsar.addBands(elevation).addBands(slope).clip(aoi) #elevation.addBands(slope).clip(aoi) #radarsar.addBands(elevation).addBands(slope).clip(aoi)
        imagen_zbrf = imagest.select('B2','B3','B4','B5').clip(aoi)
        if imgradar[1] == 0:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura)
        else:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura).addBands(imgradar[0])
        bandsf = ['B2','B3','B4','B5'] + bands
        imagen_zb = imagen_zb.select(bandsf)
        return imagen_zb
    except Exception as e:
        raise ValidationError(f"Error al obtener la imagen Planet: {str(e)}")

def imagefus(aoi,fecha1,fecha2,bands,typem):

    try:
        MAX_CLOUD_PROBABILITY = 70
        imagesti = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED').filterDate(ee.Date(fecha1), ee.Date(fecha2)).filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE',MAX_CLOUD_PROBABILITY)).filterBounds(aoi).map(maskS2clouds)
        datasets2s2 = imagesti.map(func_ssn)
        s2Clouds = ee.ImageCollection('COPERNICUS/S2_CLOUD_PROBABILITY')
        criteria = ee.Filter.And(ee.Filter.bounds(aoi), ee.Filter.date(fecha1, fecha2))
        s2Clouds = s2Clouds.filter(criteria)
        s2SrWithCloudMask = ee.Join.saveFirst('cloud_mask').apply(**{
            'primary': datasets2s2,
            'secondary': s2Clouds,
            'condition': ee.Filter.equals(**{'leftField': 'system:index', 'rightField': 'system:index'})
        })
        s2CloudMasked = ee.ImageCollection(s2SrWithCloudMask).map(maskClouds1)#.median()
        print("Numero imágenes seleccionadas: "+str(s2CloudMasked.size().getInfo()))
        # imagest = s2CloudMasked.median().select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi)

        # Carga imágenes NICFI filtradas por fecha y área de interés 
        nicfi = ee.ImageCollection('projects/planet-nicfi/assets/basemaps/americas').filter(ee.Filter.date(fecha1,fecha2)).filterBounds(aoi);
        print("Numero imágenes seleccionadas: "+str(nicfi.size().getInfo()))

        # Calcula la mediana de las imágenes NICFI y la recorta al área de interés 
        if typem==1:
            s2_cloud_masked = s2CloudMasked.median().select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi)
            imagencf = nicfi.median().clip(aoi).float().rename(['B2','B3','B4','B5'])
        else:
            s2_cloud_masked = s2CloudMasked.mode().select('B2','B3','B4','B5','B6','B7','B8','B8A','B11','B12').clip(aoi)
            imagencf = nicfi.mode().clip(aoi).float()#.rename(['B2','B3','B4','B5'])

        ##Proceso de Fusion
        bandast = imagencf.select(["R"]).add(imagencf.select(["N"])).divide(2).rename("BS")

        imagencf = imagencf.addBands(bandast)

        bandasn = {'B': ["B2"], 'G': ["B3"], 'R': ["B4"], 'N': ["B8", "B8A"], 'BS': ["B5", "B6", "B7", "B11", "B12"]}
        bandshp = []
        for key, bands in bandasn.items():
            pan = imagencf.select([key])
            crs = 'EPSG:3116'
            pan_proj = pan.reproject(crs=crs, scale=4.7)
            for band in bands:
                ms = s2_cloud_masked.select([band])
                ms_proj = ms.reproject(crs=crs, scale=10)
                sharpened = geeSharp.sharpen(ms_proj, pan_proj, "simpleMean")  # simpleMean brovey SFIM
                bandshp.append(sharpened)
        nstph = ee.Image(bandshp[0])
        for j in range(1, len(bandshp)):
            nband = ee.Image(bandshp[j])
            nstph = nstph.addBands(nband)

        imagest = nstph.select(['B2', 'B3', 'B4', 'B6', 'B8', 'B11', 'B12'])
        #Definicion de Indices
        ndvi = indndf(imagest, ['B8','B4'],'ndvi')
        mndwi = indndf(imagest, ['B3','B11'],'mndwi')
        ndbi = indndf(imagest, ['B11','B8'],'ndbi')
        ndmir = indndf(imagest, ['B11','B12'],'ndmir')
        ndrb = indndf(imagest, ['B4','B2'],'ndrb')
        pri = indndf(imagest, ['B2','B3'],'pri')
        ndsi = indndf(imagest, ['B3','B11'],'ndsi')
        ndgb = indndf(imagest, ['B3','B2'],'ndgb')
        bai = indndf(imagest, ['B8','B11'],'bai')
        gndvi = indndf(imagest, ['B8','B3'],'gndvi')
        nbr = indndf(imagest, ['B8','B12'],'nbr')
        ndmi = indndf(imagest, ['B8','B11'],'ndmi')
        ndwi = indndf(imagest, ['B3','B8'],'ndwi')
        ndgi = indndf(imagest, ['B3','B4'],'ndgi')
        evi = evind(imagest,['B2','B8','B4'])
        lai = laind(imagest,['B2','B8','B4'])
        satvi = satvind(imagest,['B4','B11','B12'])
        gcvi = gcvind(imagest,['B3','B8'])
        savi = savind(imagest,['B4','B8'])
        gli = glind(imagest,['B2','B3','B4'])
        mcari = mcarind(imagest,['B3','B4','B6'])
        mmri = mmrind(imagest,['B3','B4','B8','B11'])
        nddi = nddind(imagest,['B3','B4','B8'])
        nli = nlind(imagest,['B4','B8'])
        avi = avind(imagest,['B4','B8'])
        bsi = bsind(imagest,['B2','B4','B8','B11'])
        si = sind(imagest,['B2','B3','B4'])
        arvi = arvind(imagest,['B2','B4','B8'])

        imagen_ind =ndvi.addBands(mndwi).addBands(ndbi).addBands(ndmir).addBands(ndrb).addBands(pri).addBands(ndsi).addBands(ndgb).addBands(bai).addBands(gndvi).addBands(nbr).addBands(ndmi).addBands(ndwi).addBands(ndgi).addBands(evi).addBands(lai).addBands(satvi).addBands(gcvi).addBands(savi).addBands(gli).addBands(mcari).addBands(mmri).addBands(nddi).addBands(nli).addBands(avi).addBands(bsi).addBands(si).addBands(arvi)
        
        #DEM - STRM
        dataset_dem = ee.Image('USGS/SRTMGL1_003').clip(aoi);
        elevation = dataset_dem.select('elevation');
        slope = ee.Terrain.slope(elevation);

        ##COMPONENTES PRINCIPALES
        componentsImage = tcfusion(imagest)

        #RADAR
        bandsrd = ['VV-VH','VVdVH','VHdVV']
        imgradar = radar(aoi,fecha1, fecha2,bandsrd,1)

        #Texturas
        # Escala y convierte a byte la banda NIR 
        nir = imagest.select('B8').unitScale(0, 1).multiply(255).byte(); # Escala y convierte a byte la banda NIR 
        square = ee.Kernel.square(1); # Define un kernel cuadrado para texturas
        # Calcula las texturas GLCM en la banda NIR
        glcm = nir.glcmTexture(1,square); 
        # Selecciona las métricas GLCM relevantes 
        btextura = glcm.select('B8_contrast','B8_corr','B8_dent','B8_dvar','B8_diss','B8_ent','B8_asm','B8_var','B8_savg','B8_svar','B8_sent')
        
        # #NICFI
        # nicfi = ee.ImageCollection('projects/planet-nicfi/assets/basemaps/americas').filter(ee.Filter.date(fecha1,fecha2)).filterBounds(aoi);
        # imagencf = nicfi.median().clip(aoi).float()
        #Stack datos de radar, ndvi, evi, imagen nicfi y cortada al area de interes.
        # imagen_radar = radarsar.addBands(elevation).addBands(slope).clip(aoi) #elevation.addBands(slope).clip(aoi) #radarsar.addBands(elevation).addBands(slope).clip(aoi)
        imagen_zbrf = imagest.select('B2','B3','B4','B6','B8','B11','B12').clip(aoi)
        if imgradar[1] == 0:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura)
        else:
          imagen_zb = imagen_zbrf.addBands(elevation).addBands(slope).addBands(imagen_ind).addBands(componentsImage).addBands(btextura).addBands(imgradar[0])
        bandsf = ['B2','B3','B4','B6','B8','B11','B12']+bands
        imagen_zb = imagen_zb.select(bandsf)
        return imagen_zb
    except Exception as e:
        raise ValidationError(f"Error al obtener la imagen fusionada: {str(e)}")

def get_mapid(var_ad,image,vis_params,geometry,paletas):
    mapid = {"Mosaico": [image, vis_params]}
    for i in var_ad:
        imagentm = image.select(i)
        if i == "elevation":
          vmin = -10
          vmax = 4000
        else:
            min_max = imagentm.reduceRegion(
              reducer=ee.Reducer.minMax(),
              geometry=geometry.centroid().buffer(5000),
              scale=30,
              bestEffort=True,
              maxPixels=1e6)
            vmin = min_max.get(i+"_min").getInfo()
            vmax = min_max.get(i+"_max").getInfo()
        j = "otros" if i not in paletas.keys() else i
        ColorVis = {'min': vmin, 'max':vmax, 'palette': list(paletas[j]) , 'bands': [i]}
        mapid[i] = [imagentm, ColorVis]
    return mapid

def get_analysis_mosaic_tile_url(analysis_data, vis_params=None):
    """
    Inicializa Earth Engine y retorna el tile URL de la imagen SRTM recortada según el AOI definido
    en el análisis. Se espera que analysis_data sea un diccionario validado con las claves:
      - project_id, sensor, date_from, date_to, aoi_method, mosaic_type,
        aoi_geojson (dict o string JSON) y additional_variables (lista).
    """
    try:
        initialize_gee()

        # Procesar el AOI
        aoi_geojson = analysis_data.get("aoi_geojson")
        if not aoi_geojson:
            raise ValidationError("No se ha proporcionado una geometría válida (aoi_geojson).")
        if isinstance(aoi_geojson, str):
            try:
                aoi_geojson = json.loads(aoi_geojson)
            except Exception as e:
                raise ValidationError(f"Error al convertir la cadena a JSON: {str(e)}")
        # Convertir a ee.Geometry si aún no lo es
        if not isinstance(aoi_geojson, ee.Geometry):
            geometry = ee.Geometry(aoi_geojson)
        else:
            geometry = aoi_geojson

        # Otros parámetros
        sensor = analysis_data.get("sensor")

        date_from = analysis_data.get("date_from")
        date_to = analysis_data.get("date_to")
        # Convertir fechas a cadena ISO si es necesario
        if not isinstance(date_from, str):
            date_from = date_from.isoformat()
        if not isinstance(date_to, str):
            date_to = date_to.isoformat()

        mosaic_type = analysis_data.get("mosaic_type")
        additional_variables = analysis_data.get("additional_variables", [])
        # Si additional_variables son instancias, extraer sus IDs
        if additional_variables and hasattr(additional_variables[0], "id"):
            additional_variables = [var.id for var in additional_variables]

        
        image = None
        vis_params = None
        dictvad = {1: 'bai', 2: 'evi', 3: 'gcvi', 4: 'gli', 5: 'gndvi', 6: 'lai', 7: 'mmri', 8: 'mndwi', 9: 'nbr', 10: 'ndbi', 
            11: 'ndgb', 12: 'ndgi', 13: 'ndmi', 14: 'ndmir', 15: 'ndrb', 16: 'ndsi', 17: 'ndvi', 18: 'ndwi', 19: 'nli', 
            20: 'pri', 21: 'satvi', 22: 'savi', 23: 'brightness', 24: 'wetness', 25: 'greenness', 26: 'B5_contrast', 
            27: 'B5_corr', 28: 'B5_dent', 29: 'B5_dvar', 30: 'B5_diss', 31: 'B5_ent', 32: 'B5_asm', 33: 'B5_sent', 
            34: 'B5_savg', 35: 'B5_svar', 36: 'B5_var', 37: 'VV-VH', 38: 'HHdVV', 39: 'rvi', 40: 'HVdHH', 41: 'VHdVV', 
            42: 'VVdVH', 43: 'HVdVV + HH', 44: 'HH', 45: 'HV', 46: 'VV', 47: 'VH', 48: 'nddi', 49: 'avi', 50: 'bsi', 
            51: 'si', 52: 'arvi', 53: 'mcari', 54: 'msavi2', 55: 'mtvi2', 56: 'tgi', 57: 'vari', 58: 'elevation', 59: 'slope'}
        
        dictvad2 = {1: 'bai', 2: 'evi', 3: 'gcvi', 4: 'gli', 5: 'gndvi', 6: 'lai', 7: 'mmri', 8: 'mndwi', 9: 'nbr', 10: 'ndbi', 
            11: 'ndgb', 12: 'ndgi', 13: 'ndmi', 14: 'ndmir', 15: 'ndrb', 16: 'ndsi', 17: 'ndvi', 18: 'ndwi', 19: 'nli', 
            20: 'pri', 21: 'satvi', 22: 'savi', 23: 'brightness', 24: 'wetness', 25: 'greenness', 26: 'B8_contrast', 
            27: 'B8_corr', 28: 'B8_dent', 29: 'B8_dvar', 30: 'B8_diss', 31: 'B8_ent', 32: 'B8_asm', 33: 'B8_sent', 
            34: 'B8_savg', 35: 'B8_svar', 36: 'B8_var', 37: 'VV-VH', 38: 'HHdVV', 39: 'rvi', 40: 'HVdHH', 41: 'VHdVV', 
            42: 'VVdVH', 43: 'HVdVV + HH', 44: 'HH', 45: 'HV', 46: 'VV', 47: 'VH', 48: 'nddi', 49: 'avi', 50: 'bsi', 
            51: 'si', 52: 'arvi', 53: 'mcari', 54: 'msavi2', 55: 'mtvi2', 56: 'tgi', 57: 'vari', 58: 'elevation', 59: 'slope'}
        
        paletas = {'bai': cm.get_palette("RdYlGn"), 'evi': cm.get_palette("YlOrRd"), 'gcvi': cm.get_palette("RdYlGn"), 'gli': cm.get_palette("RdYlGn"), 'gndvi': cm.get_palette("RdYlGn"), 'lai': cm.get_palette("RdYlGn"), 
        'mmri': cm.get_palette("PuBuGn"), 'mndwi': cm.get_palette("Blues"), 'nbr': cm.get_palette("YlOrRd"), 'ndbi': cm.get_palette("YlOrRd"), 'ndgb': cm.get_palette("PuBuGn"), 'ndgi': cm.get_palette("PuBuGn"), 
        'ndmi': cm.get_palette("PuBuGn"), 'ndmir': cm.get_palette("PuBuGn"), 'ndrb': cm.get_palette("PuBuGn"), 'ndsi': cm.get_palette("PuBuGn"), 'ndvi': cm.get_palette("ndvi"), 'ndwi': cm.get_palette("ndwi"), 
        'nli': cm.get_palette("PuBuGn"), 'pri': cm.get_palette("YlOrRd"), 'satvi': cm.get_palette("RdYlGn"), 'savi': cm.get_palette("RdYlGn"), 'brightness': cm.get_palette("Greys"), 'wetness': cm.get_palette("PuBuGn"), 
        'greenness': cm.get_palette("RdYlGn"), 'B5_contrast': cm.get_palette("YlOrRd"), 'B5_corr': cm.get_palette("Greys"), 'B5_dent': cm.get_palette("YlOrRd"), 'B5_dvar': cm.get_palette("YlOrRd"), 
        'B5_diss': cm.get_palette("YlOrRd"), 'B5_ent': cm.get_palette("YlOrRd"), 'B5_asm': cm.get_palette("YlOrRd"), 'B5_sent': cm.get_palette("YlOrRd"), 'B5_savg': cm.get_palette("YlOrRd"), 
        'B5_svar': cm.get_palette("YlOrRd"), 'B5_var': cm.get_palette("YlOrRd"), 'VV-VH': cm.get_palette("PuBuGn"), 'HHdVV': cm.get_palette("PuBuGn"), 'rvi': cm.get_palette("RdYlGn"), 'HVdHH': cm.get_palette("PuBuGn"),
         'VHdVV': cm.get_palette("PuBuGn"), 'VVdVH': cm.get_palette("PuBuGn"), 'HVdVV + HH': cm.get_palette("PuBuGn"), 'HH': cm.get_palette("Greys"), 'HV': cm.get_palette("Greys"), 'VV': cm.get_palette("Greys"), 
         'VH': cm.get_palette("Greys"), 'nddi': cm.get_palette("YlOrRd"), 'avi': cm.get_palette("RdYlGn"), 'bsi': cm.get_palette("YlOrRd"), 'si': cm.get_palette("PuBuGn"), 'arvi': cm.get_palette("RdYlGn"), 
         'mcari': cm.get_palette("YlOrRd"), 'msavi2': cm.get_palette("RdYlGn"), 'mtvi2': cm.get_palette("RdYlGn"), 'tgi': cm.get_palette("RdYlGn"), 'vari': cm.get_palette("RdYlGn"), 'elevation': cm.get_palette("dem"), 
         'slope': cm.get_palette("YlOrRd")}
        
        print("additional_variables recibidas:", additional_variables)
        print("Mosaic type:", mosaic_type.id)
        print("Sensor seleccionado:", sensor.id)
        if sensor.id == 3:
            var_ad = [dictvad2[key] for key in additional_variables]
        else:
            var_ad = [dictvad[key] for key in additional_variables]
            print("Variables adicionales convertidas:", var_ad)
          
        if sensor.id == 1:
            ##LANDSAT
            image = gimagelt(geometry,date_from,date_to,var_ad,mosaic_type.id)
            vis_params = {'min': 0.0, 'max': 0.2, 'bands': ['B4', 'B3', 'B2']}
            list_mapid = get_mapid(var_ad,image,vis_params,geometry,paletas)
        elif sensor.id == 2:
            ##SENTINEL-1
            image = radar(geometry,date_from,date_to,var_ad,mosaic_type.id)[0]
            vis_params = {'min': -20, 'max': 0.5, 'bands': ['VH', 'VV', 'VH']}
            list_mapid = get_mapid(var_ad,image,vis_params,geometry,paletas)
        elif sensor.id == 3:
            ##SENTINEL-2
            image = gimagest(geometry,date_from, date_to,var_ad,mosaic_type.id)
            vis_params = {'min': 0, 'max': 0.3, 'bands': ['B5', 'B4', 'B3']}
            list_mapid = get_mapid(var_ad,image,vis_params,geometry,paletas)
        elif sensor.id == 4:
            ##PLANETSCOPE
            image = imagepl(geometry,date_from, date_to,var_ad,mosaic_type.id)
            vis_params = {'min': 120, 'max': 4464, 'gamma': 1.8, 'bands': ['B5', 'B4', 'B3']}
            list_mapid = get_mapid(var_ad,image,vis_params,geometry,paletas)
        elif sensor.id == 5:
            ##PLANETSCOPE+SENTINEL-2
            image = imagefus(geometry,date_from, date_to,var_ad,mosaic_type.id)
            vis_params = {'min': 64, 'max': 5464, 'gamma': 1.8, 'bands': ['B8', 'B4', 'B11']}
            list_mapid = get_mapid(var_ad,image,vis_params,geometry,paletas)
        else:
            raise ValidationError("No se ha seleccionado un tipo de sensor.")

        # if vis_params is None:
        #     vis_params = {
        #         "min": 0,
        #         "max": 3000,
        #         "palette": ["blue", "green", "yellow", "orange", "red"],
        #     }
        
        urlimg = {}
        for i in list_mapid:
            map_id_dict = list_mapid[i][0].getMapId(list_mapid[i][1])
            tile_url = map_id_dict["tile_fetcher"].url_format
            urlimg[i] = tile_url
        return urlimg, list_mapid

    except Exception as e:
        raise ValidationError(f"Error al obtener el tile: {str(e)}")