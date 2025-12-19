"""
Script rapide pour scanner et intégrer la caméra EasyCamera (EcamX)
sur l'IP candidate 10.25.16.31
"""

import os
import sys
import django

# Configuration Django
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from scripts.scan_ecamx_camera import scan_ip_for_camera, integrate_camera_to_django

def main():
    print("\n" + "="*70)
    print("SCAN RAPIDE EASYCAMERA (ECAMX)")
    print("="*70)
    print("Recherche de la caméra EasyCamera sur 10.25.16.31...")
    print("="*70 + "\n")
    
    # Scanner l'IP candidate
    ip = "10.25.16.31"
    result = scan_ip_for_camera(ip)
    
    if result and result.get('is_camera'):
        cam_type = result.get('camera_type_info', {})
        manufacturer = cam_type.get('manufacturer', '')
        
        print(f"\n{'='*70}")
        print(f"[OK] CAMERA DETECTEE SUR {ip}")
        print(f"{'='*70}")
        print(f"Fabricant détecté: {manufacturer}")
        print(f"Confiance: {cam_type.get('confidence', 0)}%")
        print(f"Ports ouverts: {result.get('open_ports', [])}")
        print(f"{'='*70}\n")
        
        # Vérifier si c'est une EasyCamera
        if 'EasyCamera' in manufacturer or 'EcamX' in manufacturer or result.get('http_responding'):
            print("Intégration dans SECURIVISION...")
            camera = integrate_camera_to_django(result, 'Zone Principale', auto_confirm=True)
            
            if camera:
                print(f"\n{'='*70}")
                print(f"[OK] SUCCES - CAMERA INTEGREE")
                print(f"{'='*70}")
                print(f"Nom: {camera.name}")
                print(f"IP: {camera.ip_address}")
                print(f"Localisation: {camera.location}")
                print(f"Statut: {camera.status}")
                print(f"\nAccédez au dashboard: http://127.0.0.1:8000/dashboard/cameras/")
                print(f"{'='*70}\n")
            else:
                print("\n❌ Erreur lors de l'intégration")
        else:
            print(f"\n[!] Camera detectee mais ne semble pas etre une EasyCamera")
            print(f"Fabricant: {manufacturer}")
            response = input("Intégrer quand même? (o/n): ")
            if response.lower() == 'o':
                camera = integrate_camera_to_django(result, 'Zone Principale', auto_confirm=True)
                if camera:
                    print(f"[OK] Camera {camera.name} integree!")
    else:
        print(f"\n{'='*70}")
        print(f"[X] AUCUNE CAMERA DETECTEE SUR {ip}")
        print(f"{'='*70}\n")
        print("Vérifications à faire:")
        print("  1. La caméra EasyCamera est-elle allumée?")
        print("  2. Est-elle connectée au réseau 10.25.16.xxx?")
        print("  3. Les ports 80 et 554 sont-ils ouverts?")
        print("\nEssayez de scanner tout le réseau:")
        print("  python scripts\\scan_ecamx_camera.py")

if __name__ == "__main__":
    main()

