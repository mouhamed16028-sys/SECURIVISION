# Installation InsightFace pour Reconnaissance Faciale

## Problème Actuel

Le script `register_my_face.py` nécessite InsightFace pour générer des embeddings faciaux de qualité. Sans InsightFace, un fallback basique est utilisé mais la précision sera moindre.

## Solution Recommandée : Installer InsightFace

### Option 1 : Installation Simple (Recommandée)

```bash
pip install insightface
```

### Option 2 : Installation avec Modèle Spécifique

```bash
pip install insightface
# Les modèles seront téléchargés automatiquement au premier usage
```

### Option 3 : Installation Complète avec Dépendances

```bash
pip install insightface onnxruntime onnxruntime-gpu
```

## Vérification de l'Installation

```bash
python -c "import insightface; print('InsightFace installé:', insightface.__version__)"
```

## Alternative : Utiliser le Fallback

Si vous ne pouvez pas installer InsightFace, le script utilise maintenant un fallback avec OpenCV/MTCNN, mais :

⚠️ **Limitations du fallback:**
- Précision réduite (embeddings basiques basés sur histogrammes)
- Reconnaissance moins fiable
- Recommandé uniquement pour tests

## Après Installation

1. **Réessayer l'enregistrement:**
   ```bash
   python scripts/register_my_face.py --samples 10
   ```

2. **Vérifier que ça fonctionne:**
   ```bash
   python tests/test_my_face_recognition.py
   ```

## Dépannage

### Erreur: "No module named 'insightface'"
- Vérifiez que vous êtes dans le bon environnement virtuel
- Réinstallez: `pip install --upgrade insightface`

### Erreur: "Model not found"
- Les modèles seront téléchargés automatiquement au premier usage
- Ou téléchargez manuellement depuis: https://github.com/deepinsight/insightface

### Performance lente
- InsightFace utilise le CPU par défaut
- Pour GPU: `pip install onnxruntime-gpu` (nécessite CUDA)

