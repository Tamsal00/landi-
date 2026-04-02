from django.contrib import admin
from .models import Location
from leaflet.admin import LeafletGeoAdmin

@admin.register(Location)
class LocationAdmin(LeafletGeoAdmin):  # Leaflet para renderizar mapas en el administrador
    list_display = ('name', 'coordinates')
