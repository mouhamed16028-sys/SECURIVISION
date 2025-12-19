"""
Script pour scanner tout le réseau 10.25.16.xxx et trouver la caméra EasyCamera
"""

import os
import sys
import django

# Configuration Django
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
django.setup()

from scripts.scan_ecamx_camera import scan_network, integrate_camera_to_django

def main():
    print("\n" + "="*70)
    print("RECHERCHE EASYCAMERA SUR LE RESEAU 10.25.16.xxx")
    print("="*70)
    print("Ce scan peut prendre 2-3 minutes...")
    print("="*70 + "\n")
    
    # Scanner tout le réseau
    cameras_found = scan_network('10.25.16', range(1, 255))
    
    print(f"\n{'='*70}")
    print(f"RESULTATS: {len(cameras_found)} appareil(s) detecte(s)")
    print(f"{'='*70}\n")
    
    if not cameras_found:
        print("[X] Aucun appareil detecte sur le reseau 10.25.16.xxx")
        print("\nVerifications:")
        print("  - La camera EasyCamera est-elle allumee?")
        print("  - Est-elle connectee au reseau?")
        print("  - Le reseau est-il correct (10.25.16.xxx)?")
        return
    
    # Chercher spécifiquement EasyCamera
    easycameras = []
    other_cameras = []
    
    for cam in cameras_found:
        cam_type = cam.get('camera_type_info', {})
        manufacturer = str(cam_type.get('manufacturer', '')).lower()
        
        if 'easycamera' in manufacturer or 'ecamx' in manufacturer:
            easycameras.append(cam)
        else:
            other_cameras.append(cam)
    
    # Afficher les résultats
    if easycameras:
        print(f"[OK] {len(easycameras)} EasyCamera trouvee(s):\n")
        for cam in easycameras:
            print(f"  IP: {cam['ip']}")
            print(f"  Ports: {cam.get('open_ports', [])}")
            print(f"  Fabricant: {cam.get('camera_type_info', {}).get('manufacturer', 'Unknown')}")
            print()
        
        # Intégrer automatiquement
        print("Integration dans SECURIVISION...\n")
        for cam in easycameras:
            camera = integrate_camera_to_django(cam, 'Zone Principale', auto_confirm=True)
            if camera:
                print(f"[OK] Camera {camera.name} integree!")
                print(f"    Accedez au dashboard: http://127.0.0.1:8000/dashboard/cameras/\n")
    else:
        print("[!] Aucune EasyCamera specifiquement identifiee")
        
        if other_cameras:
            print(f"\n{len(other_cameras)} autre(s) appareil(s) detecte(s) (peut-etre la camera):\n")
            for cam in other_cameras[:5]:  # Afficher les 5 premiers
                print(f"  IP: {cam['ip']}")
                print(f"  Ports: {cam.get('open_ports', [])}")
                print(f"  HTTP: {'Oui' if cam.get('http_responding') else 'Non'}")
                print(f"  RTSP: {'Oui' if cam.get('rtsp_responding') else 'Non'}")
                print()
            
            if len(other_cameras) > 5:
                print(f"  ... et {len(other_cameras) - 5} autre(s)")
            
            print("\nVoulez-vous integrer ces appareils comme cameras?")
            response = input("Integrer tous les appareils detectes? (o/n): ")
            
            if response.lower() == 'o':
                for cam in other_cameras:
                    camera = integrate_camera_to_django(cam, 'Zone Principale', auto_confirm=True)
                    if camera:
                        print(f"[OK] Camera {camera.name} integree!")

if __name__ == "__main__":
    main()

























