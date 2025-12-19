# Guide d'Installation - Reconnaissance Faciale SECURIVISION

## Vue d'ensemble

Le système SECURIVISION utilise **InsightFace** pour la reconnaissance faciale dans la zone privée. InsightFace est une solution moderne et performante qui combine détection et reconnaissance faciale.

## Installation

### 1. Installation automatique (recommandé)

```bash
python scripts/setup_face_recognition.py
```

Ce script va :
- Installer les dépendances nécessaires
- Télécharger les modèles InsightFace
- Tester l'installation
- Créer les répertoires nécessaires

### 2. Installation manuelle

#### Dépendances Python

```bash
pip install insightface==0.7.3
pip install opencv-python==4.8.1.78
pip install numpy==1.24.3
pip install mtcnn==0.1.1
```

#### Téléchargement des modèles

Les modèles InsightFace seront téléchargés automatiquement au premier lancement. Ils sont sauvegardés dans `~/.insightface/models/`.

## Architecture

### Services

1. **InsightFaceService** (`backend/insightface_service.py`)
   - Détection et extraction de visages
   - Génération d'embeddings faciaux (512 dimensions)
   - Comparaison de visages

2. **FaceDetector** (`backend/face_detector.py`)
   - Détection MTCNN (fallback si InsightFace indisponible)
   - Extraction de visages depuis détections YOLO

3. **FaceRecognitionService** (`backend/face_recognition_service.py`)
   - Comparaison d'embeddings avec base de données
   - Gestion du cache des encodages
   - Calcul de similarité cosinus

### Flux de traitement

1. **Détection YOLO** → Personne détectée
2. **Extraction faciale** → InsightFace extrait le visage
3. **Génération embedding** → 512 dimensions
4. **Reconnaissance** → Comparaison avec base de données
5. **Décision** → Autorisation ou incident

## Utilisation

### 1. Créer des personnes autorisées

Via l'admin Django :
- Aller dans `Cameras > Personnes Autorisées`
- Créer une nouvelle personne
- Ajouter des encodages faciaux

### 2. Capturer des visages

```bash
python scripts/register_faces.py --name "John Doe" --employee-id "EMP001" --samples 5
```

### 3. API REST

#### Tester le système
```bash
GET /api/face-test/
```

#### Ajouter un encodage
```bash
POST /api/face-encoding/
{
  "person_id": 1,
  "encoding": [0.123, 0.456, ...],  # 512 dimensions
  "encoding_type": "insightface"
}
```

Ou avec une image base64 :
```bash
POST /api/face-encoding/
{
  "person_id": 1,
  "image": "base64_encoded_image",
  "encoding_type": "insightface"
}
```

#### Reconnaître un visage
```bash
POST /api/face-recognize/
{
  "image": "base64_encoded_image"
}
```

## Configuration

### Seuil de similarité

Par défaut : `0.6` (60%)

Modifiable dans `backend/intelligence_engine.py` :
```python
self.face_recognition_threshold = 0.6
```

### Modèle InsightFace

Modèles disponibles :
- `buffalo_l` (recommandé) - Plus précis
- `buffalo_m` - Équilibre
- `buffalo_s` - Plus rapide
- `antelopev2` - Alternative

Modifiable dans `backend/intelligence_engine.py` :
```python
self.face_service = get_insightface_service('buffalo_l')
```

## Dépannage

### InsightFace non disponible

Si InsightFace n'est pas installé, le système utilise automatiquement MTCNN + FaceDetector (fallback).

### Modèles non téléchargés

Les modèles sont téléchargés automatiquement. Si problème :
1. Vérifier la connexion internet
2. Télécharger manuellement depuis : https://github.com/deepinsight/insightface
3. Placer dans `~/.insightface/models/`

### Erreurs de mémoire

Si problèmes de mémoire avec `buffalo_l`, utiliser `buffalo_s` :
```python
self.face_service = get_insightface_service('buffalo_s')
```

## Performance

- **Détection** : ~50-100ms par frame
- **Reconnaissance** : ~10-20ms par comparaison
- **Précision** : >95% avec seuil 0.6

## Support

Pour plus d'informations :
- Documentation InsightFace : https://github.com/deepinsight/insightface
- Issues GitHub : [votre repo]






