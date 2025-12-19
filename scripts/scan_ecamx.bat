@echo off
REM Script batch pour scanner et intégrer la caméra EcamX dans SECURIVISION

echo ========================================
echo SCAN ECAMX - DETECTION CAMERA
echo ========================================
echo.

cd /d "%~dp0\.."

REM Activer l'environnement virtuel si présent
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
)

echo Lancement du scan reseau...
echo.

REM Exécuter le script Python via Django shell
python manage.py shell < scripts\scan_ecamx_camera.py

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================
    echo SCAN TERMINE AVEC SUCCES
    echo ========================================
) else (
    echo.
    echo ========================================
    echo ERREUR LORS DU SCAN
    echo ========================================
)

pause

























