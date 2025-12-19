"""
Script pour intégrer la caméra USB EasyCamera dans SECURIVISION
"""

import os
import sys
import django

# Configuration Django
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from api.models import Camera

def main():
    print("\n" + "="*70)
    print("INTEGRATION CAMERA USB EASYCAMERA DANS SECURIVISION")
    print("="*70 + "\n")
    
    # Vérifier si la caméra existe déjà
    existing = Camera.objects.filter(name__icontains='EasyCamera').first()
    
    if existing:
        print(f"[!] Camera EasyCamera existe deja:")
        print(f"    Nom: {existing.name}")
        print(f"    IP: {existing.ip_address}")
        print(f"    Localisation: {existing.location}")
        print(f"    Statut: {existing.status}")
        print(f"\n[OK] Camera deja integree!")
        print(f"    Accedez au dashboard: http://127.0.0.1:8000/dashboard/cameras/")
        return existing
    
    # Créer la caméra USB EasyCamera
    # Pour une caméra USB, on utilise une IP locale spéciale ou le nom du périphérique
    camera = Camera.objects.create(
        name="EasyCamera 5M (USB)",
        ip_address="127.0.0.1",  # Localhost car c'est une caméra USB locale
        location="Zone Principale",
        status='active'
    )
    
    print(f"[OK] CAMERA USB EASYCAMERA INTEGREE DANS SECURIVISION")
    print(f"{'='*70}")
    print(f"Nom: {camera.name}")
    print(f"Type: Camera USB (locale)")
    print(f"Localisation: {camera.location}")
    print(f"Statut: {camera.status}")
    print(f"\nNote: Cette camera est connectee en USB, pas en reseau IP.")
    print(f"Pour utiliser le streaming video, configurez un serveur de streaming")
    print(f"qui capture la camera USB et le diffuse via RTSP/HTTP.")
    print(f"\nAccedez au dashboard: http://127.0.0.1:8000/dashboard/cameras/")
    print(f"{'='*70}\n")
    
    return camera

if __name__ == "__main__":
    main()

























