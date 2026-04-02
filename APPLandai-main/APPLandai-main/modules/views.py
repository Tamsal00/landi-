from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.views import APIView
from gee.utils import *
from gee.functions import *
from modules.analysis_graphs_clasification import *
from modules.analysis_graphs_detection import *
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
import json
import os
from .models import *
from .serializers import *
from django.shortcuts import get_object_or_404

class ProcessTypeViewSet(viewsets.ModelViewSet):
    """
    API para gestionar los tipos de proceso.
    """
    queryset = ProcessType.objects.all()
    serializer_class = ProcessTypeSerializer

class ProjectAnalysisFileViewSet(viewsets.ModelViewSet):
    """
    API para subir y gestionar archivos en ProjectAnalysisFile.
    """
    queryset = ProjectAnalysisFile.objects.all()
    serializer_class = ProjectAnalysisFileSerializer

    def create(self, request, *args, **kwargs):
        """
        Maneja la subida de archivos y su almacenamiento en el modelo.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        file_record = serializer.save()

        return Response(
            {
                "id": file_record.id,
                "name": file_record.name,
                "storage_url": file_record.storage_url,
                "file_extension": file_record.file_extension,
            }
        )
    
class ProjectViewSet(viewsets.ModelViewSet):
    """
    API para gestionar proyectos (crear, editar, eliminar, listar).
    """
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Project.objects.filter(user_id=self.request.user.id)

    def perform_create(self, serializer):
        serializer.save(user_id=self.request.user.id)

    @action(detail=True, methods=["get", "post"], url_path="analyses")
    def analyses(self, request, pk=None):
        """
        GET: Regenera el tile_url más reciente del análisis usando los datos almacenados y lo devuelve.
        POST: Crea un análisis nuevo con el tile_url generado por GEE.
        """
        project = self.get_object()

        if request.method == "GET":
            analysis = project.analyses.last()
            if not analysis:
                return Response([])

            try:
                sensor = analysis.sensor if hasattr(analysis.sensor, 'id') else Sensor.objects.get(id=analysis.sensor_id)
                mosaic_type = analysis.mosaic_type if hasattr(analysis.mosaic_type, 'id') else MosaicType.objects.get(id=analysis.mosaic_type_id)
                additional_variables_ids = list(analysis.additional_variables.values_list("id", flat=True))

                print(f"Sensor: {sensor}")
                print(f"Mosaic Type: {mosaic_type}")
                print(f"Variables: {additional_variables_ids}")
                print(f"Geojson: {str(analysis.aoi_geojson)[:500]}...")

                tile_url = get_analysis_mosaic_tile_url({
                    "sensor": sensor,
                    "additional_variables": additional_variables_ids,
                    "date_from": analysis.date_from,
                    "date_to": analysis.date_to,
                    "aoi_method": analysis.aoi_method,
                    "mosaic_type": mosaic_type,
                    "aoi_geojson": analysis.aoi_geojson,
                    "project_id": analysis.project.id,
                })

                analysis.tile_url = tile_url [0]
                print(f"Tile URL: {tile_url}")
                analysis.save()

            except Exception as e:
                return Response(
                    {"error": f"Error regenerando Tile URL: {str(e)}"},
                )

            serializer = ProjectAnalysisSerializer(analysis)
            return Response(serializer.data)

        elif request.method == "POST":
            if project.analyses.exists():
                return Response(
                    {"error": "Ya existe un análisis de imágenes para este proyecto."},
                )

            data = request.data.copy()
            data["project_id"] = project.id

            if "aoi_file" in request.FILES and not data.get("aoi_geojson"):
                try:
                    geojson = get_geojson_from_uploaded_file(request.FILES["aoi_file"])
                    data["aoi_geojson"] = geojson
                except Exception as e:
                    return Response(
                        {"error": f"Error processing AOI file: {str(e)}"},
                    )

            serializer = ProjectAnalysisSerializer(data=data)
            serializer.is_valid(raise_exception=True)
            analysis = serializer.save(project=project)

            try:
                tile_url = get_analysis_mosaic_tile_url(serializer.validated_data)
                analysis.tile_url = tile_url
                analysis.save()
            except Exception as e:
                return Response(
                    {"error": f"Error with Tile URL: {str(e)}"},
                )

            output_serializer = ProjectAnalysisSerializer(analysis)
            return Response(output_serializer.data)

    @action(detail=True, methods=["post"], url_path="upload-aoi")
    def upload_aoi(self, request, pk=None):
        """
        POST: Sube un archivo AOI, guarda su información en `ProjectAnalysisFile` y extrae la geometría.
        URL: /api/projects/<id>/upload-aoi/
        """
        project = self.get_object()
        serializer = UploadAOISerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        aoi_file = serializer.validated_data["aoi_file"]
        ext = aoi_file.name.split('.')[-1].lower()

        try:
            # Procesar el archivo y convertirlo a GeoJSON
            if ext == "zip":
                aoi_geojson = convert_shapefile_zip_to_geojson(aoi_file, caller="ProjectViewSet")
            elif ext in ["json", "geojson"]:
                aoi_geojson = get_geojson_from_uploaded_file(aoi_file)
            else:
                return Response({"error": "Type not supported."})

            # Validar que el GeoJSON contiene geometrías
            if not isinstance(aoi_geojson, dict) or "type" not in aoi_geojson:
                return Response({"error": "The file does not contain any valid geometries."})

            if aoi_geojson["type"] == "FeatureCollection" and not aoi_geojson.get("features"):
                return Response({"error": "The file does not contain any valid geometries."})

            # Guardar la información en ProjectAnalysisFile
            file_record = ProjectAnalysisFile.objects.create(
                name=aoi_file.name,
                storage_url=f"https://storage.googleapis.com/landai/{aoi_file.name}",  # Simulación
                file_extension=f".{ext}",
                aoi_geojson=aoi_geojson,
            )

            return Response(
                {
                    "id": file_record.id,
                    "name": file_record.name,
                    "storage_url": file_record.storage_url,
                    "file_extension": file_record.file_extension,
                    "aoi_geojson": file_record.aoi_geojson,
                }
            )

        except Exception as e:
            return Response({"error": f"Error: {str(e)}"})

class ProjectMapView(APIView):
    """
    API para obtener la URL del tile del mosaico generado para un proyecto.
    Se espera que el usuario acceda a:
      /api/projects/map/<project_id>/
    donde <project_id> es el ID del proyecto.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        project = get_object_or_404(Project, id=project_id, user_id=request.user.id)
        analysis = project.analyses.order_by("-created_at").first()
        if analysis and analysis.tile_url:
            return Response({"tile_url": analysis.tile_url}, status=200)
        return Response(
            {"error":  "No analysis with generated tile found for this project."}, 
            status=404)
    
class AOIMethodViewSet(viewsets.ReadOnlyModelViewSet):
    """API para obtener los métodos de AOI disponibles."""
    queryset = AOIMethod.objects.all()
    serializer_class = AOIMethodSerializer
    permission_classes = [IsAuthenticated]  

class SensorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Sensor.objects.all()
    serializer_class = SensorSerializer
    permission_classes = [IsAuthenticated]

    @action(detail=True, methods=["get"])
    def variables(self, request, pk=None):
        sensor = self.get_object()
        sensor_vars = sensor.sensor_variables.all()
        additional_vars = [sv.additional_variable for sv in sensor_vars]
        serializer = AditionalVariableSerializer(additional_vars, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"])
    def mosaic_types(self, request, pk=None):
        sensor = self.get_object()
        mosaic_types = MosaicType.objects.filter(sensor_mosaic_types__sensor=sensor).distinct()
        serializer = MosaicTypeSerializer(mosaic_types, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=["get"], url_path="default-bands")
    def default_bands(self, request, pk=None):
        """
        Devuelve las bandas por defecto (RGB) para un sensor específico.
        """
        sensor = self.get_object()
        tile_configs = AdditionalVariableTile.objects.filter(sensor=sensor)
        
        if not tile_configs.exists():
            return Response({"error": "No hay bandas configuradas para este sensor."})
        
        bands = [conf.additional_variable_tile for conf in tile_configs]
        return Response({"bands": bands})

class MosaicTypeViewSet(viewsets.ReadOnlyModelViewSet):
    """API para obtener los tipos de mosaico disponibles."""
    queryset = MosaicType.objects.all()
    serializer_class = MosaicTypeSerializer
    permission_classes = [IsAuthenticated]  

class AditionalVariableViewSet(viewsets.ReadOnlyModelViewSet):
    """API para obtener las variables adicionales disponibles."""
    queryset = AditionalVariable.objects.all()
    serializer_class = AditionalVariableSerializer
    permission_classes = [IsAuthenticated]

class SamplingOptionsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SamplingOptions.objects.all()
    serializer_class = SamplingOptionsSerializer
    permission_classes = [IsAuthenticated]

class SamplingFileViewSet(viewsets.ModelViewSet):
    """
    API para subir y gestionar archivos en SamplingFile.
    """
    queryset = SamplingFile.objects.all()
    serializer_class = SamplingFileSerializer

    def create(self, request, *args, **kwargs):
        """
        Maneja la subida de archivos, extrae `sampling_geojson` y almacena propiedades.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        file_record = serializer.save()

        return Response(
            {
                "id": file_record.id,
                "name": file_record.name,
                "storage_url": file_record.storage_url,
                "file_extension": file_record.file_extension,
                "properties": file_record.properties
            }
        )

class SamplingViewSet(viewsets.ModelViewSet):
    serializer_class = SamplingSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        project_id = self.kwargs.get("project_id")
        queryset = Sampling.objects.all()
        if project_id:
            queryset = queryset.filter(project__id=project_id)
        return queryset

    def perform_create(self, serializer):
        project_id = self.kwargs.get("project_id")  
        project = get_object_or_404(Project, id=project_id, user_id=self.request.user.id)
        serializer.save(project=project)

    @action(detail=False, methods=["post"], url_path="upload-sampling")
    def upload_sampling(self, request, project_id=None):
        project = get_object_or_404(Project, id=project_id)
        serializer = UploadSamplingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded_file = serializer.validated_data['sampling_file']
        
        file_extension = os.path.splitext(uploaded_file.name)[1].lower()
        if file_extension not in [".json", ".geojson", ".zip"]:
            return Response({"error": "Unsupported file format"})
        
        # Guardar el archivo temporalmente
        file_path = default_storage.save(f"sampling/{uploaded_file.name}", ContentFile(uploaded_file.read()))
        storage_url = default_storage.url(file_path)
        
        # Convertir ZIP a GeoJSON antes de extraer propiedades
        if file_extension == ".zip":
            with default_storage.open(file_path, "rb") as f:
                geojson_data = convert_shapefile_zip_to_geojson(f, caller="SamplingViewSet")
            if not geojson_data or "features" not in geojson_data:
                return Response({"error": "Failed to convert ZIP to GeoJSON"})
        else:
            with default_storage.open(file_path, "r") as f:
                geojson_data = json.load(f)

        # Extraer propiedades del GeoJSON con validación del `process_type`
        try:
            properties = get_property_names(geojson_data)
        except ValidationError as e:
            return Response({"error": str(e)})

        # Guardar en la base de datos
        sampling_file = SamplingFile.objects.create(
            project=project,  
            name=uploaded_file.name,
            storage_url=storage_url,
            file_extension=file_extension,
            properties=properties,
            sampling_geojson=geojson_data
        )

        return Response(SamplingFileSerializer(sampling_file).data, status=status.HTTP_201_CREATED)
        
    @action(detail=True, methods=["get", "post"], url_path="properties")
    def properties(self, request, project_id=None, pk=None):
        """
        GET: Obtiene la lista de propiedades del archivo de muestreo.
        POST: Agrupa geometrías basado en la propiedad seleccionada.
        URL: /api/projects/<id>/upload-sampling/<sampling_id>/properties/
        """
        sampling_file = get_object_or_404(SamplingFile, id=pk)

        if request.method == "GET":
            if not sampling_file.properties:
                return Response({"error": "No registered properties found in this sampling file."})
            return Response({"properties": sampling_file.properties}, status=status.HTTP_200_OK)

        elif request.method == "POST":
            property_name = request.data.get("property_selection")
            if not property_name:
                return Response({"error": "A property name must be provided for grouping."})

            if not sampling_file.properties or property_name not in sampling_file.properties:
                return Response({"error": f"The property '{property_name}' is not present in this file."})

            try:
                grouped_data = group_geometries_by_property(sampling_file_id=pk, property_name=property_name)
            except ValidationError as e:
                return Response({"error": str(e)})
            except Exception as e:
                return Response({"error": f"An error occurred while processing: {str(e)}"})

            return Response({"grouped_data": grouped_data}, status=status.HTTP_200_OK)
        
class DownloadSamplingGeojsonView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        sampling_list = Sampling.objects.filter(project_id=project_id)
        if not sampling_list.exists():
            return Response({"error": "No hay muestras para este proyecto"})

        file_path = generate_sampling_geojson(sampling_list, project_id, save_file=True)

        try:
            return Response(open(file_path, "rb"), content_type="application/json")
        except FileNotFoundError:
            return Response({"error": "No se pudo encontrar el archivo generado."})
        
class InitialDashboardDataView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):
        # Obtener muestras completas
        samples = Sampling.objects.filter(project_id=project_id)
        samples_data = SamplingMinimalSerializer(samples, many=True).data

        try:
            analysis = ProjectAnalysis.objects.get(project_id=project_id)
        except ProjectAnalysis.DoesNotExist:
            return Response({"error": "No existe análisis para este proyecto."})

        selected_bands = list(
            analysis.additional_variables.values("id", "name")
        )

        # Obtener sensor_id del análisis
        sensor_id = analysis.sensor.id

        # Buscar bandas por defecto (RGB) según sensor
        default_bands_qs = AdditionalVariableTile.objects.filter(sensor_id=sensor_id)
        default_bands = [b.additional_variable_tile for b in default_bands_qs]

        return Response({
            "samples": samples_data,
            "bands": selected_bands,
            "sensor_id": sensor_id,
            "default_bands": default_bands 
        })

class GenerateAnalysisClasificationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        band_ids = request.data.get("selected_bands", [])
        class_names = request.data.get("selected_classes", [])

        if not band_ids or not class_names:
            return Response({"error": "Faltan bandas o clases para procesar."})

        try:
            analysis = ProjectAnalysis.objects.filter(project_id=project_id).last()
            if not analysis:
                return Response({"error": "No existe análisis para este proyecto."})

            # Regenerar tile_url y mapid
            tile_result = get_analysis_mosaic_tile_url({
                "sensor": analysis.sensor,
                "additional_variables": list(analysis.additional_variables.values_list("id", flat=True)),
                "date_from": analysis.date_from,
                "date_to": analysis.date_to,
                "aoi_method": analysis.aoi_method,
                "mosaic_type": analysis.mosaic_type,
                "aoi_geojson": analysis.aoi_geojson,
                "project_id": project_id,
            })

            tile_url, list_mapid = tile_result if isinstance(tile_result, (list, tuple)) else (None, {})

            # Muestras filtradas por clase
            all_samples = Sampling.objects.filter(project_id=project_id)
            filtered_samples = all_samples.filter(class_name__in=class_names)

            # Convertir a GeoJSON
            sampling_geojson = generate_sampling_geojson(filtered_samples, project_id, save_file=False)
            geojson_features = sampling_geojson["features"]

            # Crear diccionario ID → nombre de banda
            band_lookup = {str(b.id): b.name for b in analysis.additional_variables.all()}

            # Generar gráficos + IA
            graphs = generate_test_graphs_json(
                band_ids=band_ids,
                band_lookup=band_lookup,
                samples=geojson_features,
                list_mapid=list_mapid,
            )

            result = {
                "statistics_image": [g["plot"] for g in graphs],
                "statistics_analysis": [g["analysis"] for g in graphs],  # Análisis IA 
                "correlation_matrix": None,
                "scatter_1": None,
                "scatter_2": None,
                "density": None,
                "boxplot_raw": None,
                "boxplot_clean": None,
                "cluster": None,
            }
            return Response(result)

        except Exception as e:
            return Response({"error": str(e)})

class GenerateAnalysisDetectionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        try:
            # Obtener todas las muestras del proyecto
            all_samples = Sampling.objects.filter(project_id=project_id)

            # Convertir a GeoJSON sin guardar archivo
            sampling_geojson = generate_sampling_geojson(all_samples, project_id, save_file=False)
            features = sampling_geojson["features"]

            # Generar los gráficos de detección
            graphs = generate_detection_graphs_json(features)

            # Devolver muestras y visualizaciones
            return Response({
                "samples": features,
                "class_distribution": graphs["class_distribution"],
                "boxplot_area": graphs["boxplot_area"],
                "histogram_area": graphs["histogram_area"],
                "histogram_aspect_ratio": graphs["histogram_aspect_ratio"],
                "scatter_area_aspect": graphs["scatter_area_aspect"],
            })

        except Exception as e:
            return Response({"error": str(e)})