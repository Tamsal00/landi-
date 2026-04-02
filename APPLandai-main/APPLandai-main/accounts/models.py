from django.contrib.auth.models import AbstractUser
from django.db import models

class Country(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=3, unique=True)  # Código único para cada país (ISO Alpha-3)

    def __str__(self):
        return self.name

class CustomUser(AbstractUser):
    entity = models.CharField(max_length=100, blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    country = models.ForeignKey(Country, on_delete=models.SET_NULL, related_name="users", null=True, blank=True)
    email = models.EmailField(unique=True)

    def __str__(self):
        return self.email

