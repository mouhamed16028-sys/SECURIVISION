"""
Script pour déboguer l'affichage de la caméra USB dans le dashboard
"""

import os
import sys
import django

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from api.models import Camera

def main():
    print("\n" + "="*70)
    print("DEBUG DASHBOARD - CAMERA USB")
    print("="*70 + "\n")
    
    easycamera = Camera.objects.filter(name__icontains='EasyCamera').first()
    
    if not easycamera:
        print("[X] Camera EasyCamera non trouvee")
        return
    
    print(f"[OK] Camera trouvee:")
    print(f"    ID: {easycamera.id}")
    print(f"    Nom: {easycamera.name}")
    print(f"    IP: {easycamera.ip_address}")
    print()
    
    # Vérifier les conditions de détection
    has_usb = 'USB' in easycamera.name
    has_localhost = str(easycamera.ip_address) == '127.0.0.1'
    
    print(f"Conditions de detection USB:")
    print(f"    'USB' in nom: {has_usb} ({easycamera.name})")
    print(f"    IP = 127.0.0.1: {has_localhost} ({easycamera.ip_address})")
    print()
    
    if has_usb or has_localhost:
        print("[OK] Camera sera detectee comme USB")
        print()
        print("Elements DOM qui devraient exister:")
        print(f"    - video#camera-video-{easycamera.id}")
        print(f"    - div#placeholder-{easycamera.id}")
        print(f"    - div#status-{easycamera.id}")
        print()
        print("Test dans le navigateur:")
        print("    1. Ouvrez: http://127.0.0.1:8000/dashboard/cameras/")
        print("    2. Ouvrez la console (F12)")
        print(f"    3. Tapez: document.getElementById('camera-video-{easycamera.id}')")
        print("    4. Si null, le template n'a pas genere l'element")
        print()
        print("Si les elements n'existent pas:")
        print("    - Verifiez que le template cameras.html est charge")
        print("    - Rafraichissez avec Ctrl+F5")
        print("    - Verifiez les erreurs dans la console")
    else:
        print("[!] Camera ne sera PAS detectee comme USB")
        print("    Mise a jour necessaire...")
        easycamera.name = "EasyCamera 5M (USB)"
        easycamera.ip_address = "127.0.0.1"
        easycamera.save()
        print("[OK] Camera mise a jour")

if __name__ == "__main__":
    main()

























