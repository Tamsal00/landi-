from django.db import models
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, RegexValidator
from datetime import date
from django.contrib.postgres.fields import ArrayField  

class ProcessType(models.Model):
    """Tipo de proceso dentro de un proyecto."""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class Project(models.Model):
    """Modelo base para proyectos."""
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    process_type = models.ForeignKey(ProcessType, on_delete=models.CASCADE)
    tags = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Se mantiene la relación con el usuario mediante user_id
    user_id = models.IntegerField()

    def __str__(self):
        return f"{self.name} - User ID: {self.user_id}"

class AditionalVariable(models.Model):
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class Sensor(models.Model):
    name = models.CharField(max_length=50, unique=True)
    available_from = models.DateField("Fecha de disponibilidad")
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} (Desde {self.available_from})"
    
class AdditionalVariableTile(models.Model):
    sensor = models.ForeignKey("Sensor", on_delete=models.CASCADE, related_name="sensor_bands")
    additional_variable_tile = models.CharField(max_length=10)

    class Meta:
        unique_together = ("sensor", "additional_variable_tile")  # Banda única por sensor

    def __str__(self):
        return f"Bands {self.sensor.name}: {self.additional_variable_tile}"
    
class SensorVariable(models.Model):
    sensor = models.ForeignKey('Sensor', on_delete=models.CASCADE, related_name='sensor_variables')
    additional_variable = models.ForeignKey('AditionalVariable', on_delete=models.CASCADE, related_name='sensor_variables')

    class Meta:
        verbose_name = "Variable de Sensor"
        verbose_name_plural = "Variables de Sensor"

    def __str__(self):
        return f"{self.sensor.name} - {self.additional_variable.name}"

class AOIMethod(models.Model):
    """Métodos de selección de área (AOI)."""
    name = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class MosaicType(models.Model):
    """Tipos de mosaico disponibles para análisis satelital."""
    name = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name

class SensorMosaicType(models.Model):
    sensor = models.ForeignKey('Sensor', on_delete=models.CASCADE, related_name='sensor_mosaic_types')
    mosaic_type = models.ForeignKey('MosaicType', on_delete=models.CASCADE, related_name='sensor_mosaic_types')

    def __str__(self):
        return f"{self.sensor.name} - {self.mosaic_type.name}"

class ProjectAnalysisFile(models.Model):
    """
    Modelo para almacenar los archivos AOI de ProjectAnalysis.
    Guarda el nombre del archivo, la URL en Google Cloud Storage y valida formatos permitidos.
    """
    name = models.CharField(max_length=255)  # Nombre del archivo original
    storage_url = models.URLField()  # URL en Google Cloud Storage
    file_extension = models.CharField(
        max_length=10,
        choices=[(".json", "JSON"), (".geojson", "GEOJSON"), (".zip", "ZIP")]
    )
    aoi_geojson = models.JSONField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} - {self.project_analysis}"

class ProjectAnalysis(models.Model):
    """Modelo que vincula un proyecto con un análisis satelital específico."""
    project = models.ForeignKey("Project", on_delete=models.CASCADE, related_name="analyses")
    sensor = models.ForeignKey("Sensor", on_delete=models.CASCADE)
    date_from = models.DateField("Fecha T1")
    date_to = models.DateField("Fecha T2")
    aoi_method = models.ForeignKey("AOIMethod", on_delete=models.CASCADE)
    aoi_geojson = models.JSONField(blank=True, null=True)
    aoi_file = models.ForeignKey("ProjectAnalysisFile", on_delete=models.SET_NULL, null=True, blank=True)
    mosaic_type = models.ForeignKey("MosaicType", on_delete=models.CASCADE)
    tile_url = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    additional_variables = models.ManyToManyField("AditionalVariable", blank=True, related_name="project_analyses")

    def clean(self):
        """Validaciones antes de guardar."""
        errors = {}
        min_date = self.sensor.available_from
        if self.date_from < min_date:
            errors["date_from"] = f"La fecha mínima permitida para {self.sensor.name} es {min_date}."
        if self.date_to < self.date_from:
            errors["date_to"] = "La fecha T2 no puede ser menor que T1."
        if self.date_to > date.today():
            errors["date_to"] = "La fecha T2 no puede ser mayor a la fecha actual."
        if self.aoi_method.name == "upload" and not self.aoi_file:
            errors["aoi_file"] = "Debe subir un archivo si seleccionó 'Cargar AOI'."
        if self.aoi_method.name == "draw" and not self.aoi_geojson:
            errors["aoi_geojson"] = "Debe dibujar un área si seleccionó 'Dibujar el área'."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        """El modelo ya no realiza la conversión de AOI, eso se maneja en la vista."""
        self.full_clean()  # Validaciones antes de guardar
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.project.name} - {self.sensor.name} Mosaic ({self.date_from} - {self.date_to})"
    
class SamplingOptions(models.Model):
    """Opciones de muestreo para análisis de datos (por ejemplo, 'Cargar Muestras', 'Crear Muestras')."""
    name = models.CharField(max_length=20, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.name
    
class SamplingFile(models.Model):
    """
    Modelo para almacenar los archivos de muestreo.
    Guarda el nombre del archivo, la URL en Google Cloud Storage y las propiedades extraídas.
    """
    project = models.ForeignKey("Project", on_delete=models.CASCADE, related_name="sampling_files", null=True)
    name = models.CharField(max_length=255)  # Nombre del archivo original
    storage_url = models.URLField()  # URL en Google Cloud Storage
    file_extension = models.CharField(
        max_length=10,
        choices=[(".json", "JSON"), (".geojson", "GEOJSON"), (".zip", "ZIP")]
    )
    properties = models.JSONField(blank=True, null=True)  # Lista de atributos disponibles en el archivo
    sampling_geojson = models.JSONField(blank=True, null=True)  

    def __str__(self):
        return f"{self.name}"

class Sampling(models.Model):
    """Modelo para almacenar muestras dentro de un proyecto."""
    project = models.ForeignKey("Project", on_delete=models.CASCADE, related_name="sampling")
    class_name = models.CharField(max_length=50)
    color = models.CharField(max_length=7, default="#000000")  # Color en formato HEX
    scale = models.IntegerField(blank=True, null=True)
    sampling_options = models.ForeignKey("SamplingOptions", on_delete=models.CASCADE)
    sampling_file = models.ForeignKey("SamplingFile", on_delete=models.SET_NULL, null=True, blank=True, related_name="sampling_file_ref")
    sampling_geojson = models.JSONField(blank=True, null=True)  # Datos en formato GeoJSON
    created_at = models.DateTimeField(auto_now_add=True)
    properties = models.JSONField(blank=True, null=True)

    def __str__(self):
        return f"{self.project.name} - {self.class_name}"