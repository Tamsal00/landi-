import yaml
from django.core.management.base import BaseCommand
from accounts.models import Country

class Command(BaseCommand):
    help = "Carga los países desde un archivo YAML"

    def handle(self, *args, **kwargs):
        file_path = "accounts/fixtures/countries.yaml"  # Ruta donde guardaste el archivo YAML
        
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                data = yaml.safe_load(file)

                for entry in data:
                    model = entry.get("model", "")
                    if model == "accounts.country":
                        pk = entry["pk"]
                        fields = entry["fields"]
                        country, created = Country.objects.get_or_create(
                            id=pk,
                            defaults={"name": fields["name"], "code": fields["code"]}
                        )

                        if created:
                            self.stdout.write(self.style.SUCCESS(f"País creado: {fields['name']}"))
                        else:
                            self.stdout.write(self.style.WARNING(f"El país {fields['name']} ya existe."))

            self.stdout.write(self.style.SUCCESS("Carga de países completada exitosamente."))

        except FileNotFoundError:
            self.stderr.write(self.style.ERROR(f"No se encontró el archivo: {file_path}"))
        except yaml.YAMLError as e:
            self.stderr.write(self.style.ERROR(f"Error en el archivo YAML: {e}"))
