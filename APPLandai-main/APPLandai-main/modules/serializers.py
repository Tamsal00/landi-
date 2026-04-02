from rest_framework import serializers
from .models import *
from django.contrib.auth import get_user_model
import json

User = get_user_model()

class ProcessTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProcessType
        fields = '__all__'  # Incluye todos los campos del modelo

class ProjectSerializer(serializers.ModelSerializer):
    process_type = ProcessTypeSerializer(read_only=True)  # Para mostrar detalles del proceso
    process_type_id = serializers.PrimaryKeyRelatedField(
        queryset=ProcessType.objects.all(), source='process_type', write_only=True
    )  # Para aceptar IDs de ProcessType al crear o actualizar un proyecto

    # Nuevo campo para mostrar detalles del usuario sin FK directa
    user = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = ['id', 'name', 'description', 'process_type', 'process_type_id', 'tags', 'created_at', 'user_id', 'user']
        read_only_fields = ['created_at', 'user_id']

    def get_user(self, obj):
        """
        Obtiene los datos del usuario desde la API de autenticación en data_auth.
        """
        try:
            user = User.objects.using('default').get(id=obj.user_id)
            return {
                "id": user.id,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
            }
        except User.DoesNotExist:
            return None  # Si el usuario no existe, retorna None

class AOIMethodSerializer(serializers.ModelSerializer):
    class Meta:
        model = AOIMethod
        fields = "__all__"


class SensorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sensor
        fields = "__all__"


class MosaicTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MosaicType
        fields = "__all__"

class SensorMosaicTypeSerializer(serializers.ModelSerializer):
    sensor_id = serializers.IntegerField(source='sensor.id', read_only=True)
    mosaic_type_id = serializers.IntegerField(source='mosaic_type.id', read_only=True)

    class Meta:
        model = SensorMosaicType
        fields = "__all__"
class AditionalVariableSerializer(serializers.ModelSerializer):
    class Meta:
        model = AditionalVariable
        fields = "__all__"

class SensorVariableSerializer(serializers.ModelSerializer):
    sensor_id = serializers.IntegerField(source='sensor.id', read_only=True)
    additional_variable_id = serializers.IntegerField(source='additional_variable.id', read_only=True)

    class Meta:
        model = SensorVariable
        fields = "__all__"

class ProjectAnalysisSerializer(serializers.ModelSerializer):
    project_id = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.all(), source="project", write_only=True
    )
    sensor = serializers.PrimaryKeyRelatedField(
        queryset=Sensor.objects.all()
    )
    aoi_method = serializers.PrimaryKeyRelatedField(
        queryset=AOIMethod.objects.all()
    )
    mosaic_type = serializers.PrimaryKeyRelatedField(
        queryset=MosaicType.objects.all()
    )
    additional_variables = serializers.PrimaryKeyRelatedField(
        many=True, queryset=AditionalVariable.objects.all()
    )
    aoi_file_id = serializers.PrimaryKeyRelatedField(
        queryset=ProjectAnalysisFile.objects.all(), source="aoi_file", write_only=True, required=False, allow_null=True
    )

    class Meta:
        model = ProjectAnalysis
        fields = [
            "id",
            "project_id",
            "sensor",
            "date_from",
            "date_to",
            "aoi_method",
            "aoi_geojson",
            "aoi_file_id",            
            "mosaic_type",
            "tile_url",
            "created_at",
            "additional_variables",
        ]
        read_only_fields = ["tile_url", "created_at"]

    def validate_aoi_geojson(self, value):
        """
        Si el campo viene como cadena vacía, lo convertimos a None.
        """
        if value == "" or value is None:
            return None
        # Si es una cadena, imprimirla y luego intentar convertirla a objeto JSON
        if isinstance(value, str):
            print("Valor de aoi_geojson recibido en cadena:", value)
            try:
                value = json.loads(value)
            except Exception as e:
                print("Error al convertir a JSON:", e)
                raise serializers.ValidationError("Value must be valid JSON.")
        return value

    def validate(self, data):
        """
        Valida que:
        1. Si `aoi_geojson` está vacío pero `aoi_file_id` está presente, lo extrae del archivo.
        2. Si `aoi_geojson` tiene contenido, se usa el valor de la petición.
        3. Si `aoi_file_id` no existe en la base de datos, devuelve un error.
        4. Valida que las variables adicionales estén disponibles para el sensor elegido.
        """
        sensor = data.get("sensor")
        aoi_file = data.get("aoi_file")  # `aoi_file_id` es convertido a `aoi_file`
        aoi_geojson = data.get("aoi_geojson")
        additional_vars = data.get("additional_variables", [])

        # Si `aoi_file_id` está presente, verificar que el archivo exista
        if aoi_file:
            try:
                aoi_file = ProjectAnalysisFile.objects.get(id=aoi_file.id)
            except ProjectAnalysisFile.DoesNotExist:
                raise serializers.ValidationError({"aoi_file_id": "El archivo AOI especificado no existe."})

        # Si `aoi_geojson` está vacío (`null` o `{}`) pero `aoi_file_id` está presente, extraemos la geometría del archivo
        if aoi_file and (not aoi_geojson or aoi_geojson == {}):
            if aoi_file.aoi_geojson:
                data["aoi_geojson"] = aoi_file.aoi_geojson  # Extrae la geometría del archivo
            else:
                raise serializers.ValidationError(
                    "El archivo AOI no contiene información válida de `aoi_geojson`. Debe subir un archivo con geometría válida."
                )

        # Si `aoi_geojson` ya tiene datos y `aoi_file_id` está presente, se usa `aoi_geojson` de la petición.
        # Esto permite modificar el área manualmente después de cargar el archivo.
        elif aoi_file and aoi_geojson and aoi_geojson != {}:
            pass  # Se permite que ambos existan, con prioridad para el `aoi_geojson` enviado

        # Si `aoi_geojson` sigue vacío y `aoi_file_id` no está presente, la petición se rechaza
        if not data.get("aoi_geojson"):
            raise serializers.ValidationError(
                "Debe proporcionar `aoi_geojson` en la petición o subir un archivo con geometría válida."
            )

        # Validar que las variables adicionales seleccionadas estén disponibles para el sensor elegido
        available_ids = set(
            sensor.sensor_variables.values_list('additional_variable_id', flat=True)
        )
        for var in additional_vars:
            if var.id not in available_ids:
                raise serializers.ValidationError({
                    "additional_variables": f"La variable '{var.name}' no está disponible para el sensor {sensor.name}."
                })

        return data
        
class ProjectAnalysisFileSerializer(serializers.ModelSerializer):
    """
    Serializador para manejar la subida y almacenamiento de archivos en ProjectAnalysisFile.
    """
    file = serializers.FileField(write_only=True)  # Recibe el archivo desde el request

    class Meta:
        model = ProjectAnalysisFile
        fields = ["id", "name", "storage_url", "file_extension", "aoi_geojson", "file"]
        read_only_fields = ["id", "storage_url", "file_extension", "aoi_geojson"]

    def create(self, validated_data):
        uploaded_file = validated_data.pop("file")

        # Simulación de almacenamiento en Google Cloud Storage
        storage_url = f"https://storage.googleapis.com/landai/{uploaded_file.name}"

        # Crear registro en la base de datos
        file_record = ProjectAnalysisFile.objects.create(
            name=uploaded_file.name,
            storage_url=storage_url,
            file_extension=os.path.splitext(uploaded_file.name)[1].lower(),
        )

        return file_record

class UploadAOISerializer(serializers.Serializer):
    aoi_file = serializers.FileField()

    def validate_aoi_file(self, value):
        valid_extensions = ['zip', 'json', 'geojson']
        ext = value.name.split('.')[-1].lower()
        if ext not in valid_extensions:
            raise serializers.ValidationError("Tipo de archivo no soportado. Use .zip, .json, .geojson")
        return value
    
class SamplingOptionsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SamplingOptions
        fields = "__all__"

class SamplingSerializer(serializers.ModelSerializer):
    project_id = serializers.PrimaryKeyRelatedField(
        queryset=Project.objects.all(), source="project", write_only=True, required=False
    )
    sampling_options = serializers.PrimaryKeyRelatedField(queryset=SamplingOptions.objects.all())
    sampling_file_id = serializers.PrimaryKeyRelatedField(
        queryset=SamplingFile.objects.all(), source="sampling_file", write_only=True, required=False, allow_null=True
    )
    sampling_geojson = serializers.JSONField(required=False, allow_null=True)

    class Meta:
        model = Sampling
        fields = [
            "id",
            "project_id",
            "class_name",
            "color",
            "scale",
            "sampling_options",
            "sampling_file_id",
            "sampling_geojson",
            "created_at",
            "properties",  
        ]
        read_only_fields = ["created_at"]

    def validate_sampling_geojson(self, value):
        """Valida que `sampling_geojson` sea un JSON válido y contenga geometrías."""
        if not value:
            return None  # Si es None, simplemente retornarlo sin validación

        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError as e:
                raise serializers.ValidationError(f"Error en GeoJSON: {str(e)}")

        # Permitir que `sampling_geojson` sea un `Polygon` o `MultiPolygon`
        allowed_types = ["Polygon", "MultiPolygon", "Point", "MultiPoint"]

        if "type" not in value or value["type"] not in allowed_types:
            raise serializers.ValidationError(
                f"El GeoJSON debe ser un `Point`, `MultiPoint`, `Polygon` o `MultiPolygon`, no `{value.get('type', 'Desconocido')}`."
            )

        return value

    def validate(self, data):
        """Valida que la muestra tenga una opción de muestreo válida solo si está presente en los datos enviados."""
        if self.partial and "sampling_options" not in data:
            return data  # No validar si no se envió el campo

        if "sampling_options" not in data:
            raise serializers.ValidationError({"sampling_options": "Debe seleccionar una opción de muestreo."})

        # Si `sampling_file_id` está presente pero no `sampling_geojson`, extraerlo del archivo
        if data.get("sampling_file") and not data.get("sampling_geojson"):
            sampling_file = data["sampling_file"]
            if sampling_file.sampling_geojson:
                data["sampling_geojson"] = sampling_file.sampling_geojson
            else:
                raise serializers.ValidationError(
                    {"sampling_file_id": "El archivo no contiene datos GeoJSON válidos."}
                )
        return data

class UploadSamplingSerializer(serializers.Serializer):
    sampling_file = serializers.FileField()

    def validate_sampling_file(self, value):
        valid_extensions = ['geojson', 'zip', 'json']
        ext = value.name.split('.')[-1].lower()
        if ext not in valid_extensions:
            raise serializers.ValidationError("Tipo de archivo no soportado. Use .geojson, .zip, .json")
        return value
    
class SamplingFileSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True)  # Archivo a subir
    project_id = serializers.PrimaryKeyRelatedField(queryset=Project.objects.all(), source="project", write_only=True)

    class Meta:
        model = SamplingFile
        fields = ["id", "project_id", "name", "storage_url", "file_extension", "properties", "sampling_geojson", "file"]
        read_only_fields = ["id", "storage_url", "file_extension", "properties", "sampling_geojson"]

    def create(self, validated_data):
        uploaded_file = validated_data.pop("file")
        project = validated_data["project"]  # Obtener el proyecto al que pertenece

        # Simulación de almacenamiento en Google Cloud Storage
        storage_url = f"https://storage.googleapis.com/landai/{uploaded_file.name}"
        ext = uploaded_file.name.split(".")[-1].lower()

        file_record = SamplingFile.objects.create(
            project=project,  # Asociar con el proyecto
            name=uploaded_file.name,
            storage_url=storage_url,
            file_extension=f".{ext}",
        )

        return file_record
    
class SamplingMinimalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sampling
        fields = ['class_name', 'color', 'sampling_geojson']