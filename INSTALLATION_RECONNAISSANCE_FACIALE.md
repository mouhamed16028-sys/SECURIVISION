# Installation Reconnaissance Faciale - Solution Simplifiée

## Problème avec dlib

L'installation de `face-recognition` échoue car `dlib` nécessite CMake et Visual Studio Build Tools sur Windows, ce qui est complexe.

## Solution : Utiliser OpenCV (Déjà installé !)

OpenCV est déjà utilisé dans votre projet pour YOLO. On peut l'utiliser pour la reconnaissance faciale sans installer dlib.

### Installation Simple

```bash
pip install opencv-contrib-python
```

**C'est tout !** Pas besoin de CMake ou Visual Studio.

### Alternative : Si opencv-contrib-python n'est pas disponible

Si vous avez déjà `opencv-python`, vous pouvez utiliser la version simplifiée qui fonctionne avec OpenCV standard.

## Configuration

### 1. Ajouter des personnes autorisées

1. Aller dans l'admin Django
2. Créer une **Personne Autorisée** (AuthorizedPerson)
3. Pour chaque personne, ajouter des **Encodages Faciaux** (FaceEncoding)

### 2. Format des encodages pour OpenCV

OpenCV LBPH nécessite des **images en niveaux de gris** (pas des vecteurs d'encodage).

#### Méthode 1 : Utiliser un script Python

Créez un script `add_face_encoding.py` :

```python
import cv2
import numpy as np
from cameras.models import AuthorizedPerson, FaceEncoding
import json

# Charger une image
image_path = "photo_personne.jpg"
image = cv2.imread(image_path)

# Convertir en niveaux de gris
gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

# Détecter le visage
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
faces = face_cascade.detectMultiScale(gray, 1.1, 4)

if len(faces) > 0:
    # Prendre le plus grand visage
    x, y, w, h = max(faces, key=lambda x: x[2] * x[3])
    face_roi = gray[y:y+h, x:x+w]
    
    # Redimensionner à 100x100
    face_roi = cv2.resize(face_roi, (100, 100))
    
    # Récupérer la personne
    person = AuthorizedPerson.objects.get(name="Nom de la personne")
    
    # Convertir en JSON
    face_array = face_roi.tolist()
    encoding_json = json.dumps(face_array)
    
    # Créer l'encodage
    FaceEncoding.objects.create(
        person=person,
        encoding=encoding_json,
        encoding_type='opencv_lbph'
    )
    
    print("✅ Encodage créé avec succès")
else:
    print("❌ Aucun visage détecté dans l'image")
```

#### Méthode 2 : Via l'interface admin (manuel)

1. Prendre une photo de la personne
2. Convertir en niveaux de gris
3. Détecter et extraire le visage
4. Redimensionner à 100x100 pixels
5. Convertir en JSON array 2D
6. Sauvegarder dans FaceEncoding avec `encoding_type='opencv_lbph'`

## Utilisation

Une fois configuré, le système utilisera automatiquement OpenCV pour la reconnaissance faciale dans la zone privée.

### Logique

- **Zone Privée + Personne détectée** :
  - ✅ Reconnaissance faciale OpenCV activée
  - ✅ Si visage reconnu comme autorisé → **Pas d'incident**
  - ❌ Si visage non reconnu → **Incident créé**

## Dépannage

### Erreur : "OpenCV face module non disponible"

**Solution** :
```bash
pip install opencv-contrib-python
```

### Erreur : "Aucun visage autorisé chargé"

**Solution** :
1. Vérifier qu'il y a des `AuthorizedPerson` avec `is_active=True`
2. Vérifier qu'il y a des `FaceEncoding` avec des images en niveaux de gris
3. Vérifier que `encoding_type='opencv_lbph'`

### Les visages ne sont pas reconnus

**Solutions** :
1. Ajouter plusieurs encodages pour la même personne (différents angles/éclairages)
2. Ajuster la tolérance dans `face_recognition_service_opencv.py` :
   ```python
   self.tolerance = 50  # Réduire pour être plus strict, augmenter pour être plus permissif
   ```
3. Vérifier la qualité des images (bon éclairage, visage bien visible)

## Avantages d'OpenCV vs face_recognition

✅ **Plus simple à installer** (pas besoin de dlib/CMake)  
✅ **Déjà disponible** dans votre projet  
✅ **Fonctionne bien** pour la reconnaissance faciale  
⚠️ **Moins précis** que face_recognition (mais suffisant pour la plupart des cas)

## Option Avancée : Installer face_recognition plus tard

Si vous voulez utiliser `face_recognition` (plus précis) plus tard :

1. Installer CMake : https://cmake.org/download/
2. Installer Visual Studio Build Tools (option "Développement Desktop en C++")
3. Ajouter CMake au PATH
4. Puis : `pip install face-recognition`

Le système utilisera automatiquement `face_recognition` s'il est disponible, sinon OpenCV en fallback.





