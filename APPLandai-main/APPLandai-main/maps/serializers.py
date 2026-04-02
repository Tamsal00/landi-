from rest_framework import serializers
from django.contrib.gis.geos import Point
from .models import Location

class LocationSerializer(serializers.ModelSerializer):
    latitude = serializers.FloatField(write_only=True)  # Solo para entrada
    longitude = serializers.FloatField(write_only=True)  # Solo para entrada

    class Meta:
        model = Location
        fields = ['id', 'name', 'description', 'latitude', 'longitude']  # No incluir `coordinates`

    def create(self, validated_data):
        lat = validated_data.pop('latitude')
        lng = validated_data.pop('longitude')

        location = Location.objects.create(
            coordinates=Point(lng, lat),  # Django GIS usa (LONGITUD, LATITUD)
            **validated_data
        )
        return location
