from django.urls import path
from .views import RegisterView, CountryListView, PasswordResetRequestView, PasswordResetConfirmView, UserDetailView, CustomTokenObtainPairView
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    # Autenticación y Tokens
    path('register/', RegisterView.as_view(), name='register'),
    path('token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Gestión de Usuarios
    path('user/', UserDetailView.as_view(), name='user-detail'),
    
    # Países
    path('countries/', CountryListView.as_view(), name='country-list'),

    # Recuperación de Contraseña
    path('password-reset/', PasswordResetRequestView.as_view(), name='password_reset'),
    path('password-reset-confirm/<str:uidb64>/<str:token>/', PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
]