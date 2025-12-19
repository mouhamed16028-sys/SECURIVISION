"""
Script pour créer une caméra Zone Privée
"""
import os
import sys
import django

sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import Camera

print("=" * 70)
print("📹 CRÉATION CAMÉRA ZONE PRIVÉE")
print("=" * 70)

# Vérifier si une caméra zone privée existe déjà
existing = Camera.objects.filter(location__icontains='priv').first()
if existing:
    print(f"\n✅ Caméra zone privée existe déjà:")
    print(f"   ID: {existing.id}")
    print(f"   Nom: {existing.name}")
    print(f"   Location: {existing.location}")
    print(f"   Is Active: {existing.is_active}")
else:
    # Créer la caméra zone privée
    camera = Camera.objects.create(
        name="ECAMX 2 (USB)",
        location="Zone Privée",
        ip_address="127.0.0.1",
        status="active",
        is_active=True
    )
    print(f"\n✅ Caméra zone privée créée:")
    print(f"   ID: {camera.id}")
    print(f"   Nom: {camera.name}")
    print(f"   Location: {camera.location}")
    print(f"   Is Active: {camera.is_active}")

print("\n" + "=" * 70)

