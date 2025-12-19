# 🚀 Guide Rapide - Scan EcamX

## ⚡ Démarrage Ultra-Rapide (30 secondes)

### Étape 1: Test Rapide de Connectivité

```bash
cd C:\Users\DIOP\SECURIVISION
python scripts\test_scan_quick.py
```

**Résultat attendu:**
- ✓ Port 80 ouvert
- ✓ Port 554 ouvert (RTSP)
- ✓ HTTP répond

### Étape 2: Scan et Intégration

**Option A - Script Batch (Plus Simple):**
```bash
# Double-cliquer sur:
scripts\scan_ecamx.bat
```

**Option B - Python Direct:**
```bash
cd C:\Users\DIOP\SECURIVISION
python scripts\scan_ecamx_camera.py
```

### Étape 3: Vérification

1. Ouvrir le dashboard: `http://127.0.0.1:8000/dashboard/cameras/`
2. Vérifier que la caméra apparaît
3. ✅ Terminé!

## 🎯 IP Candidate: 10.25.16.31

Si vous savez que votre caméra est sur **10.25.16.31**, testez directement:

```bash
python scripts\test_scan_quick.py 10.25.16.31
```

Puis intégrez:
```bash
python -c "import os, sys, django; sys.path.insert(0, os.getcwd()); os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings'); django.setup(); from scripts.scan_ecamx_camera import scan_ip_for_camera, integrate_camera_to_django; result = scan_ip_for_camera('10.25.16.31'); integrate_camera_to_django(result, 'Zone Principale', True) if result and result.get('is_camera') else print('Aucune camera detectee')"
```

## 🔧 Dépannage Rapide

### ❌ "Aucune caméra détectée"

1. **Vérifier la connexion:**
   ```bash
   ping 10.25.16.31
   ```

2. **Vérifier les ports:**
   ```bash
   telnet 10.25.16.31 80
   telnet 10.25.16.31 554
   ```

3. **Vérifier que la caméra est allumée**
   - LED allumée?
   - Câble réseau connecté?

### ❌ "Module not found"

```bash
pip install requests
```

### ❌ "Django not configured"

```bash
cd C:\Users\DIOP\SECURIVISION
python manage.py shell < scripts\scan_ecamx_camera.py
```

## 📊 Résultat Attendu

Après succès, vous devriez voir:

```
✓ CAMÉRA INTÉGRÉE DANS SECURIVISION
Nom: EcamX Camera 31
IP: 10.25.16.31
Localisation: Zone Principale
Statut: active
```

Et dans le dashboard:
- Caméra visible dans `/dashboard/cameras/`
- Statistiques mises à jour
- Prête pour la surveillance

## 🆘 Besoin d'Aide?

Consultez `README_SCAN_ECAMX.md` pour la documentation complète.

























