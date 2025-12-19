@echo off
REM Script pour scanner et intégrer la caméra EasyCamera (EcamX)

echo ========================================
echo SCAN EASYCAMERA (ECAMX) - DETECTION CAMERA
echo ========================================
echo.

cd /d "%~dp0\.."

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo Recherche de la caméra EasyCamera sur le réseau 10.25.16.xxx...
echo.

python -c "import os, sys, django; sys.path.insert(0, os.getcwd()); os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings'); django.setup(); from scripts.scan_ecamx_camera import scan_network, integrate_camera_to_django; cameras = scan_network('10.25.16', range(1, 255)); easycameras = [c for c in cameras if 'EcamX' in c.get('camera_type_info', {}).get('manufacturer', '') or 'EasyCamera' in c.get('camera_type_info', {}).get('manufacturer', '')]; print(f'\n=== EASYCAMERA TROUVEE: {len(easycameras)} ==='); [integrate_camera_to_django(cam, 'Zone Principale', True) for cam in easycameras] if easycameras else print('Aucune EasyCamera detectee. Tous les appareils trouves:', [c['ip'] for c in cameras])"

pause

























