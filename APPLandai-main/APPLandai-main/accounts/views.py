from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str
from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import get_object_or_404
from .models import CustomUser, Country
from .serializers import UserSerializer, CountrySerializer, PasswordResetRequestSerializer, PasswordResetConfirmSerializer
from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.core.mail import send_mail

User = get_user_model()

### **REGISTRO**
class RegisterView(APIView):
    def post(self, request):
        serializer = UserSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()

            # Envío de correo de bienvenida
            message = render_to_string("email_templates/welcome_email.html", {"user": user})

            send_mail(
                "Bienvenid@ a LandAI!",
                message,
                settings.EMAIL_HOST_USER,
                [user.email],
                fail_silently=False,
                html_message=message,
            )

            return Response({'message': 'User registered successfully!'}, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


### **LOGIN & GENERACIÓN DE TOKEN**
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Modifica el serializer para permitir autenticación con `email` en lugar de `username`."""
    
    username_field = User.EMAIL_FIELD  # Indica que usaremos `email` en vez de `username`

    def validate(self, attrs):
        email = attrs.get("email")
        password = attrs.get("password")

        if email and password:
            user = get_object_or_404(User, email=email)

            if not user.check_password(password):
                raise serializers.ValidationError("Invalid password.")

            refresh = RefreshToken.for_user(user)

            return {
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                }
            }
        else:
            raise serializers.ValidationError("Both email and password are required.")

class CustomTokenObtainPairView(TokenObtainPairView):
    """Vista personalizada para autenticación con `email`."""
    serializer_class = CustomTokenObtainPairSerializer


### **LISTADO DE PAÍSES**
class CountryListView(APIView):
    """
    Devuelve la lista de todos los países disponibles en la base de datos.
    """
    def get(self, request):
        countries = Country.objects.all()
        serializer = CountrySerializer(countries, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


### **SOLICITUD DE RESETEO DE CONTRASEÑA**
class PasswordResetRequestView(APIView):
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data["email"]
            user = get_object_or_404(User, email=email)

            token = PasswordResetTokenGenerator().make_token(user)
            uidb64 = urlsafe_base64_encode(force_bytes(user.pk))
            reset_link = f"{settings.FRONTEND_URL}password-reset-confirm/{uidb64}/{token}/"

            message = render_to_string("email_templates/password_reset_email.html", {
                "user": user,
                "reset_link": reset_link,
            })

            send_mail(
                "Password Reset Request",
                message,
                settings.EMAIL_HOST_USER,
                [user.email],
                fail_silently=False,
                html_message=message,
            )

            return Response({"message": "Password reset email sent."}, status=status.HTTP_200_OK)


### **CONFIRMACIÓN DE CAMBIO DE CONTRASEÑA**
class PasswordResetConfirmView(APIView):
    def post(self, request, uidb64, token):
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = get_object_or_404(User, pk=uid)

            if PasswordResetTokenGenerator().check_token(user, token):
                serializer = PasswordResetConfirmSerializer(data=request.data)
                
                if serializer.is_valid():
                    serializer.save(user)
                    return Response({"message": "Password has been reset successfully!"}, status=status.HTTP_200_OK)
                
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

            return Response({"error": "Invalid or expired token."}, status=status.HTTP_400_BAD_REQUEST)

        except (User.DoesNotExist, ValueError, TypeError):
            return Response({"error": "Invalid request."}, status=status.HTTP_400_BAD_REQUEST)


### **DETALLE Y EDICIÓN DE USUARIO**
class UserDetailView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        """ Devuelve la información del usuario autenticado """
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request):
        """ Permite actualizar los datos del usuario autenticado """
        serializer = UserSerializer(request.user, data=request.data, partial=True)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
