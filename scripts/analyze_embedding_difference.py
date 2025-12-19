"""
Analyse la différence entre les embeddings enregistrés et ceux générés lors de la détection
"""
import os
import sys
import django
import numpy as np
import cv2

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from cameras.models import AuthorizedPerson, FaceEncoding
from backend.face_detector import FaceDetector
from backend.face_recognition_service import face_recognition_service

print("=" * 70)
print("ANALYSE DIFFERENCE EMBEDDINGS")
print("=" * 70)

# 1. Charger les encodages enregistrés
face_recognition_service.load_encodings()
print(f"\nEncodages chargés: {len(face_recognition_service._encodings_cache)}")

if len(face_recognition_service._encodings_cache) == 0:
    print("❌ Aucun encodage chargé")
    sys.exit(1)

# 2. Prendre le premier encodage enregistré comme référence
reference_encoding = face_recognition_service._encodings_cache[0]
reference_person = face_recognition_service._persons_cache[0]
print(f"\nEncodage de référence: {reference_person.name}")
print(f"Dimensions: {len(reference_encoding)}")

# 3. Vérifier la similarité entre tous les encodages enregistrés
print("\n" + "=" * 70)
print("SIMILARITE ENTRE ENCODAGES ENREGISTRES")
print("=" * 70)

similarities = []
for i in range(1, min(5, len(face_recognition_service._encodings_cache))):
    stored_encoding = face_recognition_service._encodings_cache[i]
    similarity = np.dot(reference_encoding, stored_encoding)
    similarities.append(similarity)
    print(f"  Encodage {i+1}: {similarity:.4f}")

if similarities:
    avg_sim = np.mean(similarities)
    min_sim = np.min(similarities)
    max_sim = np.max(similarities)
    print(f"\n  Moyenne: {avg_sim:.4f}")
    print(f"  Min: {min_sim:.4f}")
    print(f"  Max: {max_sim:.4f}")

# 4. Vérifier le seuil
threshold = face_recognition_service.threshold
print(f"\nSeuil de reconnaissance: {threshold:.4f}")

if min_sim < threshold:
    print(f"⚠️ ATTENTION: Certains encodages enregistrés ont une similarité < seuil!")
    print(f"   Cela signifie que même vos propres encodages ne se reconnaîtraient pas entre eux.")
    print(f"   Recommandation: Réduire le seuil à {min_sim * 0.9:.4f} ou réenregistrer avec plus de cohérence")

# 5. Analyser la méthode d'extraction
print("\n" + "=" * 70)
print("METHODE D'EXTRACTION")
print("=" * 70)

face_detector = FaceDetector(use_mtcnn=True)
print(f"MTCNN disponible: {face_detector.mtcnn_detector is not None}")
print(f"Haar Cascade disponible: {face_detector.face_cascade is not None}")

# 6. Vérifier les encodages dans la base de données
print("\n" + "=" * 70)
print("ENCODAGES DANS LA BASE DE DONNEES")
print("=" * 70)

person = AuthorizedPerson.objects.filter(is_active=True).first()
if person:
    encodings = FaceEncoding.objects.filter(person=person, person__is_active=True)
    print(f"Personne: {person.name}")
    print(f"Nombre d'encodages: {encodings.count()}")
    
    encoding_types = {}
    for e in encodings:
        enc_type = e.encoding_type
        encoding_types[enc_type] = encoding_types.get(enc_type, 0) + 1
    
    print(f"Types d'encodages:")
    for enc_type, count in encoding_types.items():
        print(f"  - {enc_type}: {count}")
    
    # Vérifier les dimensions
    print(f"\nDimensions des encodages:")
    for e in encodings[:3]:  # Vérifier les 3 premiers
        enc_array = e.get_encoding_array()
        if enc_array is not None:
            print(f"  - ID {e.id}: {len(enc_array)} dimensions")
        else:
            print(f"  - ID {e.id}: INVALIDE")

# 7. Recommandations
print("\n" + "=" * 70)
print("RECOMMANDATIONS")
print("=" * 70)

if min_sim < threshold:
    print("1. ⚠️ Le seuil est trop élevé par rapport à la cohérence de vos encodages")
    print(f"   Action: Réduire le seuil à {min_sim * 0.9:.4f}")
elif min_sim >= threshold and min_sim < threshold + 0.1:
    print("1. ⚠️ Le seuil est proche de la similarité minimale entre vos encodages")
    print(f"   Action: Réduire légèrement le seuil à {threshold * 0.9:.4f} pour plus de tolérance")
else:
    print("1. ✅ Le seuil semble approprié")

print("2. Vérifier que la méthode d'extraction utilisée lors de la détection")
print("   est la même que celle utilisée lors de l'enregistrement")
print(f"   Encodages enregistrés: {list(encoding_types.keys())}")

print("3. Si le problème persiste, réenregistrer votre visage avec:")
print("   - Plus de variété d'angles et d'expressions")
print("   - Meilleure qualité d'image")
print("   - Conditions d'éclairage similaires à celles de la surveillance")

print("\n" + "=" * 70)







