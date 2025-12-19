"""
Script pour vérifier les caméras existantes
"""
import os
import sys
import django

sys.stdout.reconfigure(encoding='utf-8')

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import Camera
from django.db import models

print("=" * 70)
print("📹 CAMÉRAS EXISTANTES")
print("=" * 70)

cameras = Camera.objects.all()
print(f"\nTotal: {cameras.count()} caméra(s)\n")

for cam in cameras:
    print(f"ID: {cam.id}")
    print(f"  Nom: {cam.name}")
    print(f"  Location: '{cam.location}'")
    print(f"  Status: {cam.status}")
    print(f"  Is Active: {cam.is_active}")
    print(f"  IP: {cam.ip_address}")
    print(f"  Is Private Zone: {cam.is_private_zone()}")
    print()

# Chercher spécifiquement les caméras zone privée
print("=" * 70)
print("🔍 RECHERCHE CAMÉRAS ZONE PRIVÉE")
print("=" * 70)

# Méthode 1: location__icontains='priv'
cameras_priv1 = Camera.objects.filter(location__icontains='priv')
print(f"\n1. location__icontains='priv': {cameras_priv1.count()} caméra(s)")
for cam in cameras_priv1:
    print(f"   - {cam.name} (location: '{cam.location}')")

# Méthode 2: méthode is_private_zone()
cameras_priv2 = [cam for cam in Camera.objects.all() if cam.is_private_zone()]
print(f"\n2. Méthode is_private_zone(): {len(cameras_priv2)} caméra(s)")
for cam in cameras_priv2:
    print(f"   - {cam.name} (location: '{cam.location}')")

# Méthode 3: recherche plus large
cameras_priv3 = Camera.objects.filter(
    models.Q(location__icontains='priv') |
    models.Q(location__icontains='Priv') |
    models.Q(name__icontains='priv') |
    models.Q(name__icontains='Priv')
)
print(f"\n3. Recherche large (location ou name): {cameras_priv3.count()} caméra(s)")
for cam in cameras_priv3:
    print(f"   - {cam.name} (location: '{cam.location}')")
