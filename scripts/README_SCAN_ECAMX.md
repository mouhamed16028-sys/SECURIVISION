# Script de Scan EcamX - Documentation

## 📋 Vue d'ensemble

Ce script permet de scanner automatiquement le réseau **10.25.16.xxx** pour détecter et intégrer la caméra EcamX physique dans SECURIVISION.

## 🚀 Utilisation Rapide

### Option 1: Script Batch (Recommandé pour Windows)

```batch
# Double-cliquer sur le fichier
scripts\scan_ecamx.bat
```

### Option 2: Scan Rapide IP Candidate (10.25.16.31)

```batch
# Scanner uniquement l'IP suspecte
scripts\scan_ecamx_quick.bat
```

### Option 3: Via Django Shell

```bash
cd C:\Users\DIOP\SECURIVISION
python manage.py shell < scripts\scan_ecamx_camera.py
```

### Option 4: Via Python Direct

```bash
cd C:\Users\DIOP\SECURIVISION
python scripts\scan_ecamx_camera.py
```

## 🔧 Configuration

### Réseau à Scanner

Par défaut, le script scanne le réseau **10.25.16.1** à **10.25.16.254**.

Pour modifier, éditez dans `scan_ecamx_camera.py`:
```python
NETWORK_BASE = "10.25.16"  # Modifier ici
NETWORK_RANGE = range(1, 255)  # Range d'IPs
```

### Ports Scannés

Les ports suivants sont testés pour chaque IP:
- **80** (HTTP)
- **443** (HTTPS)
- **554** (RTSP - Streaming vidéo)
- **8000** (HTTP alternatif)
- **8080** (HTTP alternatif)
- **37777** (Port commun caméras)
- **8554** (RTSP alternatif)
- **1935** (RTMP)

## 📊 Fonctionnalités

### 1. Scan Réseau Multi-Port
- Scan parallèle avec threads (20 simultanés)
- Détection rapide des ports ouverts
- Timeout configurable (1.5s par port)

### 2. Identification Caméra
- **Détection HTTP**: Test des interfaces web caméra
- **Détection RTSP**: Test du streaming vidéo
- **Identification Fabricant**: Détection EcamX, Hikvision, Dahua, Axis, etc.
- **Test URLs Communes**: `/video`, `/stream`, `/cgi-bin`, etc.

### 3. Intégration Automatique Django
- Création automatique dans le modèle `Camera`
- Génération du nom et localisation
- Statut `active` par défaut
- URL de stream RTSP si disponible

## 📝 Exemple de Sortie

```
======================================================================
SCAN RÉSEAU: 10.25.16.x
======================================================================

[SCAN] Analyse de 10.25.16.31...
  ✓ Port 80 ouvert sur 10.25.16.31
  ✓ Port 554 ouvert sur 10.25.16.31
  ✓ 2 port(s) ouvert(s): [80, 554]
  [HTTP] Test sur port 80...
    ✓ HTTP répond sur port 80
    ✓ Caméra détectée! Type: EcamX
      Confiance: 95%
    ✓ URLs répondantes: /, /video, /stream
  [RTSP] Test sur port 554...
    ✓ RTSP répond sur port 554

======================================================================
RÉSULTATS DU SCAN
======================================================================
Durée: 12.45 secondes
Caméras trouvées: 1
======================================================================

[Caméra #1]
  IP: 10.25.16.31
  Ports ouverts: [80, 554]
  HTTP: Port 80
  RTSP: Port 554
  Fabricant: EcamX
  Confiance: 95%

======================================================================
INTÉGRATION DANS SECURIVISION
======================================================================

======================================================================
✓ CAMÉRA INTÉGRÉE DANS SECURIVISION
======================================================================
Nom: EcamX Camera 31
IP: 10.25.16.31
Localisation: Zone Principale
Statut: active
Stream URL: rtsp://10.25.16.31:554/stream
======================================================================

✅ Caméra EcamX Camera 31 intégrée avec succès!
   Accédez au dashboard: http://127.0.0.1:8000/dashboard/cameras/
```

## 🎯 Cas d'Usage

### Scanner une IP Spécifique

```python
from scripts.scan_ecamx_camera import scan_ip_for_camera, integrate_camera_to_django

# Scanner 10.25.16.31
result = scan_ip_for_camera('10.25.16.31')
if result and result.get('is_camera'):
    camera = integrate_camera_to_django(result, 'Hall d\'entrée', auto_confirm=True)
```

### Scanner Tout le Réseau

```python
from scripts.scan_ecamx_camera import scan_network

cameras = scan_network(network_base="10.25.16", network_range=range(1, 255))
```

## ⚙️ Paramètres Avancés

### Timeout de Connexion

Modifier dans `scan_ecamx_camera.py`:
```python
CONNECTION_TIMEOUT = 1.5  # Secondes
HTTP_TIMEOUT = 2  # Secondes
```

### Nombre de Threads

Modifier dans la fonction `scan_network()`:
```python
max_workers=20  # Nombre de scans parallèles
```

## 🔍 Dépannage

### Aucune Caméra Détectée

1. **Vérifier la connexion réseau**
   ```bash
   ping 10.25.16.31
   ```

2. **Vérifier les ports manuellement**
   ```bash
   telnet 10.25.16.31 80
   telnet 10.25.16.31 554
   ```

3. **Vérifier que la caméra est allumée**
   - LED de la caméra allumée
   - Câble réseau connecté

4. **Vérifier le réseau**
   - La caméra est sur le même réseau (10.25.16.xxx)?
   - Le firewall bloque-t-il les ports?

### Caméra Détectée mais Non Intégrée

1. Vérifier les logs Django
2. Vérifier que la base de données est accessible
3. Vérifier les permissions d'écriture

### Erreur "Module not found"

```bash
# S'assurer d'être dans le répertoire du projet
cd C:\Users\DIOP\SECURIVISION

# Activer l'environnement virtuel
venv\Scripts\activate

# Installer les dépendances si nécessaire
pip install requests
```

## 📦 Dépendances

- **Django**: Framework web
- **requests**: Bibliothèque HTTP
- **socket**: Bibliothèque standard Python (incluse)

Installation:
```bash
pip install requests
```

## 🔐 Sécurité

- Le script ne modifie pas la configuration de la caméra
- Aucune authentification requise pour le scan
- Les données sont uniquement lues (pas d'écriture sur la caméra)

## 📞 Support

En cas de problème:
1. Vérifier les logs du script
2. Vérifier la connectivité réseau
3. Vérifier que Django est correctement configuré

## 🎉 Résultat Attendu

Après exécution réussie:
- ✅ La caméra EcamX est visible dans `/admin/api/camera/`
- ✅ La caméra apparaît dans `/dashboard/cameras/`
- ✅ Les statistiques du dashboard sont mises à jour
- ✅ La caméra peut être utilisée pour la surveillance

























