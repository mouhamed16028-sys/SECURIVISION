@echo off
REM Script rapide pour scanner l'IP candidate 10.25.16.31

echo ========================================
echo SCAN RAPIDE ECAMX - IP 10.25.16.31
echo ========================================
echo.

cd /d "%~dp0\.."

if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

python -c "import os, sys, django; sys.path.insert(0, os.getcwd()); os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings'); django.setup(); from scripts.scan_ecamx_camera import scan_ip_for_camera, integrate_camera_to_django; result = scan_ip_for_camera('10.25.16.31'); print('\nResultat:', result); integrate_camera_to_django(result, 'Zone Principale', True) if result and result.get('is_camera') else print('Aucune camera detectee')"

pause

























