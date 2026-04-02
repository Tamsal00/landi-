from allauth.account.signals import user_signed_up
from django.dispatch import receiver
from .models import CustomUser

@receiver(user_signed_up)
def save_profile_on_google_login(request, user, **kwargs):
    social_account = user.socialaccount_set.filter(provider='google').first()
    if social_account:
        extra_data = social_account.extra_data
        print(f"Google Account Data: {extra_data}") 
        # Guardar los datos adicionales en el usuario personalizado
        #user.city = extra_data.get('locale', '')  
        #user.country = extra_data.get('country', '')
        user.save()