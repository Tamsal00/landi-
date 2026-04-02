from django.contrib.gis.db import models

class Location(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    coordinates = models.PointField()  # Campo para coordenadas geográficas (lat/lon)

    def __str__(self):
        return self.name