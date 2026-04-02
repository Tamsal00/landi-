import os
import yaml
from django.core.management.base import BaseCommand
from django.apps import apps

class Command(BaseCommand):
    help = "Carga datos desde archivos YAML en la carpeta 'fixtures'"

    def add_arguments(self, parser):
        parser.add_argument('file', type=str, help="Nombre del archivo YAML (sin la ruta completa)")

    def handle(self, *args, **kwargs):
        file_name = kwargs['file']

        # Obtener la ruta del archivo YAML
        BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        file_path = os.path.join(BASE_DIR, 'fixtures', file_name)

        if not os.path.exists(file_path):
            self.stdout.write(self.style.ERROR(f"No se encontró el archivo: {file_path}"))
            return

        with open(file_path, 'r', encoding='utf-8') as file:
            data = yaml.safe_load(file)

        if not isinstance(data, list):
            self.stdout.write(self.style.ERROR("El archivo YAML debe contener una lista de objetos."))
            return

        # Insertar los datos en la base de datos
        for entry in data:
            try:
                model_name = entry["model"]
                app_label, model_class = model_name.split('.')
                Model = apps.get_model(app_label, model_class)

                fields = entry["fields"]
                obj, created = Model.objects.get_or_create(**fields)

                if created:
                    self.stdout.write(self.style.SUCCESS(f"Se agregó: {obj}"))
                else:
                    self.stdout.write(self.style.WARNING(f"Ya existe: {obj}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"Error al procesar {entry}: {e}"))

        self.stdout.write(self.style.SUCCESS("Carga de datos completada."))
