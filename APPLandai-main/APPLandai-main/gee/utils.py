import os, shapefile, tempfile, zipfile, json, random
from shapely.ops import transform
from pyproj import CRS, Transformer
from collections import defaultdict
from django.apps import apps
from django.conf import settings
from shapely.geometry import shape, mapping, MultiPolygon, Polygon, MultiPoint, Point
from shapely.ops import unary_union
from django.core.exceptions import ValidationError
from modules.models import SamplingFile
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

def convert_shapefile_zip_to_geojson(zip_file_obj, caller):
    """
    Convierte un archivo ZIP que contiene un shapefile en un objeto GeoJSON o JSON.
    - `ProjectViewSet`: Devuelve `MultiPolygon`.
    - `SamplingViewSet`: Devuelve cada punto y polígono como un `Feature` separado dentro de `FeatureCollection`.
    """
    try:
        with tempfile.TemporaryDirectory() as tmpdirname:
            zip_path = os.path.join(tmpdirname, "temp.zip")

            # Guardar el contenido del ZIP en un archivo temporal
            with open(zip_path, "wb") as f:
                for chunk in zip_file_obj.chunks():
                    f.write(chunk)

            # Extraer el ZIP
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                zip_ref.extractall(tmpdirname)

            # Buscar el archivo .shp y .prj en todas las subcarpetas
            shp_file = None
            prj_path = None
            for root, _, files in os.walk(tmpdirname):
                for file in files:
                    if file.endswith(".shp"):
                        shp_file = os.path.join(root, file)
                    elif file.endswith(".prj"):
                        prj_path = os.path.join(root, file)
                if shp_file:
                    break

            if not shp_file:
                raise Exception("No se encontró un archivo .shp en el ZIP.")

            # Leer el CRS desde el archivo .prj si existe, sino asumir EPSG:4326
            if prj_path and os.path.exists(prj_path):
                with open(prj_path, "r") as prj_file:
                    prj_text = prj_file.read()
                src_crs = CRS.from_wkt(prj_text)
            else:
                src_crs = CRS.from_epsg(4326)

            # Transformer para convertir el CRS a EPSG:4326
            transformer = Transformer.from_crs(src_crs, CRS.from_epsg(4326), always_xy=True)

            # Leer el Shapefile
            reader = shapefile.Reader(shp_file)
            fields = [field[0] for field in reader.fields[1:]]

            if not reader.shapeRecords():
                raise Exception("El shapefile no tiene registros.")

            geojson_data = {"type": "FeatureCollection", "features": []}
            polygon_geometries = []

            for sr in reader.shapeRecords():
                attributes = dict(zip(fields, sr.record))
                geom = shape(sr.shape.__geo_interface__)
                geom_transformed = transform(transformer.transform, geom)

                feature = {
                    "type": "Feature",
                    "geometry": mapping(geom_transformed),
                    "properties": attributes
                }

                # Si es polígono, agregar a la lista para `ProjectViewSet`
                if isinstance(geom_transformed, (Polygon, MultiPolygon)):
                    polygon_geometries.append(geom_transformed)

                # Agregar cada punto o polígono como Feature separado
                geojson_data["features"].append(feature)

            # Si el caller es `ProjectViewSet`, devolver solo MultiPolygon
            if caller == "ProjectViewSet":
                multi_polygon = MultiPolygon(polygon_geometries)
                return {
                    "type": "MultiPolygon",
                    "coordinates": mapping(multi_polygon)["coordinates"]
                }

            # Si el caller es `SamplingViewSet`, devolver la FeatureCollection con cada punto y polígono separado
            if caller == "SamplingViewSet":
                return geojson_data  # Mantiene cada punto y polígono como Feature separado

    except Exception as e:
        return {"error": "Failed to convert ZIP to GeoJSON", "details": str(e)}
    
def union_geojson_geometries(geojson):
    """
    Toma un objeto GeoJSON que es un FeatureCollection. Devuelve un MultiPolygon
    con todas las geometrías combinadas sin perder estructuras individuales.
    """
    features = geojson.get("features", [])
    if not features:
        raise ValueError("El FeatureCollection no contiene features.")
    
    # Convertir cada feature en un objeto Shapely
    geometries = [shape(feature["geometry"]) for feature in features]

    # Intentar fusionar las geometrías en un MultiPolygon
    merged_geometries = unary_union(geometries)

    # Si la unión da como resultado un solo polígono, lo convertimos en MultiPolygon
    if isinstance(merged_geometries, Polygon):
        merged_geometries = MultiPolygon([merged_geometries])
    elif not isinstance(merged_geometries, MultiPolygon):
        raise ValueError("La unión de las geometrías no produjo un MultiPolygon válido.")

    return {
        "type": "MultiPolygon",
        "coordinates": mapping(merged_geometries)["coordinates"]
    }

def get_geojson_from_uploaded_file(aoi_file):
    """
    Lee un archivo .json o .geojson (InMemoryUploadedFile) y retorna un objeto GeoJSON
    que contenga únicamente la geometría esencial (los campos "type" y "coordinates").
    Si el objeto leído es un FeatureCollection, une todas sus geometrías en un solo Polygon.
    """
    file_content = aoi_file.read().decode("utf-8")
    print("Contenido del archivo subido:", file_content)
    geojson = json.loads(file_content)
    
    # Si es un FeatureCollection, unificar sus geometrías
    if geojson.get("type") == "FeatureCollection":
        try:
            return union_geojson_geometries(geojson)
        except Exception as e:
            raise ValueError(f"Error al unir las geometrías: {str(e)}")
    # Si es una Feature, extraer su geometría
    elif geojson.get("type") == "Feature" and "geometry" in geojson:
        geometry = geojson["geometry"]
        return {"type": geometry.get("type"), "coordinates": geometry.get("coordinates")}
    # Si ya está en formato Polygon
    elif "type" in geojson and "coordinates" in geojson:
        return {"type": geojson["type"], "coordinates": geojson["coordinates"]}
    else:
        raise ValueError("El archivo no contiene una geometría válida.")
    
def get_property_names(geojson_data):
    if "features" in geojson_data and len(geojson_data["features"]) > 0:
        property_names = list(geojson_data["features"][0]["properties"].keys())
        return property_names
    return []

def generate_random_color():
    """Generates a random hex color code."""
    return "#{:06x}".format(random.randint(0, 0xFFFFFF))

def group_geometries_by_property(sampling_file_id, property_name):
    try:
        sampling_file = SamplingFile.objects.get(id=sampling_file_id)
    except SamplingFile.DoesNotExist:
        raise ValidationError(f"Sampling file with ID {sampling_file_id} not found.")

    if not sampling_file.sampling_geojson or "features" not in sampling_file.sampling_geojson:
        raise ValidationError("The sampling file does not contain valid GeoJSON data.")

    # Obtener el proyecto asociado para verificar el tipo de proceso
    project = sampling_file.project
    process_type = project.process_type.id  # 1: Puntos y polígonos, 2: Solo polígonos

    geometries_by_value = defaultdict(list)
    assigned_colors = {}

    for feature in sampling_file.sampling_geojson["features"]:
        feature_properties = feature.get("properties", {})
        property_value = feature_properties.get(property_name, "Unknown")

        # Convertir la geometría en objeto Shapely
        geometry = shape(feature["geometry"])

        # Si `process_type` es 2, los puntos no están permitidos
        if process_type == 2 and geometry.geom_type in ["Point", "MultiPoint"]:
            raise ValidationError(f"El proceso seleccionado solo permite 'Polygon' o 'MultiPolygon', pero se encontró '{geometry.geom_type}'.")

        # Agrupar por propiedad
        geometries_by_value[property_value].append(geometry)

        # Asignar color si es necesario
        if property_value not in assigned_colors:
            assigned_colors[property_value] = generate_random_color()

    # Validar cantidad de clases únicas si el `process_type` es 1
    unique_classes = list(geometries_by_value.keys())

    if process_type == 1 and len(unique_classes) < 2:
        raise ValidationError(f"La propiedad '{property_name}' debe contener al menos 2 clases diferentes.")

    grouped_features = []
    for property_value, geometries in geometries_by_value.items():
        if process_type == 1 and all(g.geom_type == "Point" for g in geometries):
            # Si todas las geometrías son puntos y se permite, formateamos MultiPoint correctamente
            geometry_type = "MultiPoint"
            coordinates = [[[g.x, g.y]] for g in geometries]  # Formato anidado
        elif len(geometries) > 1:
            # Si hay más de una geometría, creamos un MultiPolygon
            multipolygon = MultiPolygon([g for g in geometries if g.geom_type in ["Polygon", "MultiPolygon"]])
            geometry_type = "MultiPolygon"
            coordinates = mapping(multipolygon)["coordinates"]
        else:
            # Si solo hay una geometría, usamos su tipo original
            geometry_type = geometries[0].geom_type
            coordinates = mapping(geometries[0])["coordinates"]

        grouped_feature = {
            "class_name": property_value,
            "color": assigned_colors[property_value], 
            "sampling_options": 1, 
            "sampling_geojson": {
                "type": geometry_type,
                "coordinates": coordinates
            },
            "properties": [property_name] 
        }
        grouped_features.append(grouped_feature)

    return grouped_features

import os
import json

def generate_sampling_geojson(sampling_list, project_id, save_file=True):
    """
    Genera un GeoJSON con las muestras.
    Si `save_file=True`, lo guarda en disco local en la carpeta geojson_exports/;
    Si `save_file=False`, retorna el objeto GeoJSON en memoria.
    """
    geojson_data = {
        "type": "FeatureCollection",
        "features": []
    }

    for sample in sampling_list:
        feature = {
            "type": "Feature",
            "geometry": sample.sampling_geojson,
            "properties": {
                "class_name": sample.class_name,
                "color": sample.color,
                "scale": sample.scale,
                "sampling_options": sample.sampling_options.id if sample.sampling_options else None
            }
        }
        geojson_data["features"].append(feature)

    if save_file:
        geojson_str = json.dumps(geojson_data, ensure_ascii=False, indent=2)

        # Directorio local (creado si no existe)
        folder_path = os.path.join(os.getcwd(), "geojson_exports")
        os.makedirs(folder_path, exist_ok=True)

        # Guardar el archivo local
        file_name = f"sampling_project_{project_id}.geojson"
        file_path = os.path.join(folder_path, file_name)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(geojson_str)

        return file_path  # Retorna ruta local completa
    else:
        return geojson_data
