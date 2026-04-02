from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    # Configuración del panel de administración para usuarios personalizados
    model = CustomUser
    list_display = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff']
