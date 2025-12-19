"""
Vérifier la configuration des notifications email
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import SystemConfig, SystemSettings

print("=" * 70)
print("CONFIGURATION NOTIFICATIONS EMAIL")
print("=" * 70)

# Vérifier SystemConfig
print("\n1. SystemConfig (nouveau système - utilisé par dashboard):")
config = SystemConfig.objects.filter(key='notifications_email').first()
if config:
    print(f"   Clé: {config.key}")
    print(f"   Valeur: {config.value}")
    print(f"   Type: {config.value_type}")
    print(f"   Valeur interprétée: {config.get_value()}")
else:
    print("   Aucune configuration trouvée pour 'notifications_email'")

# Vérifier SystemSettings
print("\n2. SystemSettings (ancien système):")
try:
    settings = SystemSettings.get_settings()
    print(f"   email_notifications_enabled: {settings.email_notifications_enabled}")
    print(f"   email_recipients: {settings.email_recipients}")
except Exception as e:
    print(f"   Erreur: {e}")

# Test de la logique
print("\n3. Test de la logique d'envoi:")
notifications_email_config = SystemConfig.get_config('notifications_email', None)
if notifications_email_config is not None:
    if notifications_email_config is False:
        print("   Résultat: EMAILS DESACTIVES (SystemConfig)")
    else:
        print("   Résultat: EMAILS ACTIVES (SystemConfig)")
else:
    try:
        settings = SystemSettings.get_settings()
        if settings.email_notifications_enabled:
            print("   Résultat: EMAILS ACTIVES (SystemSettings)")
        else:
            print("   Résultat: EMAILS DESACTIVES (SystemSettings)")
    except:
        print("   Résultat: EMAILS ACTIVES (par défaut)")

print("\n" + "=" * 70)







