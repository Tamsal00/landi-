import ee
from django.conf import settings

def initialize_gee():
    try:
        credentials = ee.ServiceAccountCredentials(settings.GEE_SERVICE_ACCOUNT, settings.GEE_PRIVATE_KEY_FILE)
        ee.Initialize(credentials)
        print("GEE Inicializado correctamente")
    except Exception as e:
        print("Error al inicializar GEE:", e)
