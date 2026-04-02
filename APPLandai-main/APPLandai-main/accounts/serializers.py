from rest_framework import serializers
from django.contrib.auth.hashers import make_password
from .models import CustomUser, Country
from django.contrib.auth import get_user_model

User = get_user_model()

### **SERIALIZADOR DE USUARIO**
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'password', 
                  'entity', 'phone', 'country']
        extra_kwargs = {
            'password': {'write_only': True},
            'email': {'required': True},
            'username': {'required': True}
        }

    def validate_username(self, value):
        """Verificar si el username ya está en uso, sin contar el usuario actual en actualizaciones"""
        request = self.context.get('request')
        user = request.user if request else None
        
        if CustomUser.objects.filter(username=value).exclude(id=user.id if user else None).exists():
            raise serializers.ValidationError("El nombre de usuario ya está en uso. Intente con otro.")
        return value

    def validate_email(self, value):
        """Verificar si el email ya está registrado, sin contar el usuario actual en actualizaciones"""
        request = self.context.get('request')
        user = request.user if request else None
        
        if CustomUser.objects.filter(email=value.lower()).exclude(id=user.id if user else None).exists():
            raise serializers.ValidationError("Ya existe una cuenta con este email.")
        return value.lower()  # Convertir a minúsculas para evitar registros duplicados por mayúsculas

    def create(self, validated_data):
        """Cifrar la contraseña antes de guardar el usuario usando set_password()"""
        user = CustomUser(**validated_data)
        user.set_password(validated_data['password'])  
        user.save()
        return user

    def update(self, instance, validated_data):
        """Manejo especial de actualización de contraseña"""
        if "password" in validated_data:
            instance.set_password(validated_data["password"])
        return super().update(instance, validated_data)


### **SERIALIZADOR DE PAÍS**
class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ['id', 'name', 'code']


### **SOLICITUD DE RESETEO DE CONTRASEÑA**
class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

    def validate_email(self, value):
        """
        Verifica si el correo existe en la base de datos (sin diferenciar mayúsculas y minúsculas).
        """
        if not User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("No hay ninguna cuenta asociada a este correo.")
        return value.lower()  # Convertir a minúsculas para evitar inconsistencias


### **CONFIRMACIÓN DE CAMBIO DE CONTRASEÑA**
class PasswordResetConfirmSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        """Validar que la nueva contraseña tenga al menos 8 caracteres."""
        if len(value) < 8:
            raise serializers.ValidationError("La contraseña debe tener al menos 8 caracteres.")
        return value

    def save(self, user):
        """Guardar la nueva contraseña del usuario."""
        user.set_password(self.validated_data["password"])  
        user.save()
