from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),  # Admin
    path('api/', include('accounts.urls')),  # API para registro y login personalizado
    path('accounts/', include('allauth.urls')),  # Django-allauth para Google
    path('api/', include('modules.urls')), # API para proyectos
]
