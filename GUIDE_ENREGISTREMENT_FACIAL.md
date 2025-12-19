# Guide Complet : Enregistrement Facial

## 🎯 Objectif

Enregistrer votre visage dans le système pour être reconnu automatiquement dans la **Zone Privée**.

## 📋 Prérequis

### 1. Vérifier les Dépendances

```bash
# Vérifier InsightFace
python -c "import insightface; print('OK')"

# Si erreur, installer :
pip install insightface opencv-python numpy
```

### 2. Télécharger les Modèles

```bash
python scripts/setup_face_recognition.py
```

Cela télécharge automatiquement les modèles InsightFace nécessaires.

## 🚀 Méthode 1 : Enregistrement Automatique (RECOMMANDÉ)

### Pour Enregistrer Votre Visage

```bash
python scripts/register_my_face.py
```

**Ce script :**
- ✅ Crée votre profil automatiquement
- ✅ Capture 8-10 échantillons de votre visage
- ✅ Génère les encodages faciaux
- ✅ Vérifie la qualité de l'enregistrement
- ✅ Teste la reconnaissance immédiatement

### Instructions Pas à Pas

1. **Lancer le script :**
   ```bash
   python scripts/register_my_face.py
   ```

2. **Suivre les instructions à l'écran :**
   - Placez-vous face à la webcam
   - Assurez-vous d'avoir un bon éclairage
   - Regardez directement la caméra

3. **Capturer les échantillons :**
   - Appuyez sur **'s'** pour capturer un échantillon
   - Bougez légèrement entre chaque capture (gauche, droite, haut, bas)
   - Répétez 8-10 fois
   - Appuyez sur **'q'** pour terminer

4. **Vérification :**
   - Le script teste automatiquement la reconnaissance
   - Vous verrez un résumé de l'enregistrement

## 🎥 Méthode 2 : Enregistrement via Webcam Interactive

### Script Générique pour Toute Personne

```bash
python scripts/register_faces.py
```

**Utilisation :**
```python
from scripts.register_faces import capture_face_samples

# Enregistrer une personne
capture_face_samples(
    person_name="Jean Dupont",
    employee_id="EMP001",
    num_samples=10
)
```

## 📝 Méthode 3 : Enregistrement via API

### Via l'API REST

**Endpoint :** `POST /api/face-encoding/`

**Requête :**
```json
{
    "person_id": 1,
    "image": "base64_encoded_image",
    "encoding_type": "insightface"
}
```

**Exemple avec curl :**
```bash
curl -X POST http://localhost:8000/api/face-encoding/ \
  -H "Content-Type: application/json" \
  -d '{
    "person_id": 1,
    "image": "base64_image_data_here"
  }'
```

## 👤 Méthode 4 : Via l'Interface Django Admin

### Étape 1 : Créer une Personne Autorisée

1. Accéder à l'admin Django : `http://localhost:8000/admin/`
2. Aller dans **"Personnes Autorisées"**
3. Cliquer sur **"Ajouter"**
4. Remplir :
   - **Nom complet** : Votre nom
   - **Matricule** : Votre ID employé (optionnel)
   - **Département** : Votre département (optionnel)
   - **Actif** : ✅ Cocher

5. Cliquer sur **"Enregistrer"**

### Étape 2 : Ajouter des Encodages Faciaux

1. Ouvrir la personne créée
2. Dans la section **"Encodages faciaux"**, cliquer sur **"Ajouter un autre Encodage facial"**
3. Utiliser l'API ou un script pour générer l'encodage

## ✅ Vérification de l'Enregistrement

### Vérifier dans Django Admin

1. Aller dans **"Personnes Autorisées"**
2. Vérifier que votre nom apparaît
3. Vérifier le nombre d'encodages (doit être > 0)

### Vérifier via Script

```bash
python tests/test_my_face_recognition.py
```

Ce script teste la reconnaissance sous différentes conditions.

### Vérifier via API

```bash
python manage.py shell
```

```python
from cameras.models import AuthorizedPerson, FaceEncoding

# Compter les personnes
persons = AuthorizedPerson.objects.filter(is_active=True)
print(f"Personnes autorisées: {persons.count()}")

# Vérifier vos encodages
me = AuthorizedPerson.objects.get(name="Mouhamed DIOP")
encodings = FaceEncoding.objects.filter(person=me)
print(f"Encodages pour {me.name}: {encodings.count()}")
```

## 🎯 Bonnes Pratiques

### 1. Qualité des Échantillons

✅ **À FAIRE :**
- Bon éclairage (lumière naturelle de préférence)
- Visage bien centré dans le cadre
- Regard direct vers la caméra
- Expression neutre
- Plusieurs angles (frontal, légèrement de côté)
- 8-10 échantillons minimum

❌ **À ÉVITER :**
- Éclairage insuffisant ou trop fort
- Visage partiellement caché
- Lunettes de soleil
- Masque facial
- Visage trop petit dans l'image

### 2. Nombre d'Échantillons

- **Minimum recommandé** : 5 échantillons
- **Optimal** : 8-10 échantillons
- **Maximum** : 15-20 échantillons (au-delà, peu de gain)

### 3. Mise à Jour

**Quand ré-enregistrer :**
- Changement de coiffure significatif
- Ajout/retrait de barbe
- Changement de lunettes
- Après plusieurs échecs de reconnaissance

## 🔧 Dépannage

### Problème : "InsightFace non disponible"

**Solution :**
```bash
pip install insightface
python scripts/setup_face_recognition.py
```

### Problème : "Aucun visage détecté"

**Causes possibles :**
1. Éclairage insuffisant
2. Visage trop loin de la caméra
3. Caméra non accessible

**Solutions :**
1. Améliorer l'éclairage
2. Se rapprocher de la caméra (50-100 cm)
3. Vérifier que la webcam fonctionne :
   ```bash
   python -c "import cv2; cap = cv2.VideoCapture(0); print('OK' if cap.isOpened() else 'ERREUR')"
   ```

### Problème : "Erreur lors de la génération d'embedding"

**Solution :**
1. Vérifier que les modèles sont téléchargés :
   ```bash
   python scripts/setup_face_recognition.py
   ```
2. Vérifier les logs pour plus de détails

### Problème : "Personne non reconnue après enregistrement"

**Solutions :**
1. **Ré-enregistrer avec plus d'échantillons** :
   ```bash
   python scripts/register_my_face.py
   ```

2. **Baisser le seuil de reconnaissance** (dans `settings_dev.py`) :
   ```python
   FACE_RECOGNITION_THRESHOLD = 0.5  # Au lieu de 0.6
   ```

3. **Vérifier la qualité des échantillons** :
   - Relancer l'enregistrement avec meilleur éclairage
   - Capturer sous différents angles

## 📊 Statistiques d'Enregistrement

### Vérifier les Statistiques

```bash
python manage.py shell
```

```python
from cameras.models import AuthorizedPerson, FaceEncoding
from django.db.models import Count

# Statistiques globales
stats = AuthorizedPerson.objects.annotate(
    encoding_count=Count('face_encodings')
).values('name', 'encoding_count')

for stat in stats:
    print(f"{stat['name']}: {stat['encoding_count']} encodage(s)")
```

## 🎓 Exemple Complet

### Enregistrement de "Mouhamed DIOP"

```bash
# 1. Lancer le script
python scripts/register_my_face.py

# 2. Suivre les instructions
# - Appuyer sur 's' 8-10 fois
# - Bouger légèrement entre chaque capture
# - Appuyer sur 'q' pour terminer

# 3. Vérifier
python tests/test_my_face_recognition.py
```

### Résultat Attendu

```
✅ Profil: Mouhamed DIOP (ID: 1)
📸 Capture de 8 échantillons...
✅ Échantillon 1/8 capturé
✅ Échantillon 2/8 capturé
...
💾 Enregistrement des 8 encodings...
✅ 8 encodages enregistrés
🔍 Vérification de l'enregistrement...
✅ Reconnaissance réussie ! Score: 0.85
```

## 🔐 Sécurité

### Données Stockées

- **Encodages faciaux** : Vecteurs numériques (512 dimensions)
- **Pas d'images** : Seuls les encodages sont stockés
- **Confidentialité** : Les encodages ne peuvent pas être utilisés pour reconstruire le visage

### Accès

- Seuls les administrateurs peuvent voir/modifier les enregistrements
- Les encodages sont liés à un profil personne
- Possibilité de désactiver une personne sans supprimer les données

## 📞 Support

En cas de problème :

1. **Vérifier les logs** :
   ```bash
   python manage.py runserver
   # Regarder les messages dans la console
   ```

2. **Lancer le diagnostic** :
   ```bash
   python scripts/diagnostic_surveillance.py
   ```

3. **Tester la reconnaissance** :
   ```bash
   python tests/test_my_face_recognition.py
   ```

## ✅ Checklist d'Enregistrement

- [ ] InsightFace installé
- [ ] Modèles téléchargés
- [ ] Webcam accessible
- [ ] Bon éclairage
- [ ] 8-10 échantillons capturés
- [ ] Encodages enregistrés dans la base
- [ ] Test de reconnaissance réussi
- [ ] Vérification dans Django Admin

## 🎯 Prochaines Étapes

Après l'enregistrement :

1. ✅ **Tester la reconnaissance** :
   ```bash
   python tests/test_my_face_recognition.py
   ```

2. ✅ **Vérifier dans la zone privée** :
   - Se placer devant la caméra de zone privée
   - Vérifier que vous êtes reconnu
   - Vérifier qu'aucun incident n'est créé (si entre 8h-18h)

3. ✅ **Vérifier le dashboard** :
   - Les incidents ne doivent pas apparaître pour vous (si autorisé)

---

**Note :** Pour enregistrer d'autres personnes, utilisez le même processus ou créez-les via l'admin Django puis ajoutez les encodages via l'API.






