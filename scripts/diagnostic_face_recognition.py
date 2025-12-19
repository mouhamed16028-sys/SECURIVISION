"""
Diagnostic de la reconnaissance faciale pour la zone privée
"""
import os
import sys
import django
import numpy as np
import logging

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from cameras.models import AuthorizedPerson, FaceEncoding
from backend.face_recognition_service import face_recognition_service
from api.models import SystemConfig

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("=" * 70)
print("DIAGNOSTIC RECONNAISSANCE FACIALE - ZONE PRIVEE")
print("=" * 70)

# 1. Vérifier les personnes enregistrées
print("\n1. Personnes autorisées enregistrées:")
persons = AuthorizedPerson.objects.filter(is_active=True)
if persons.exists():
    for p in persons:
        encodings = FaceEncoding.objects.filter(person=p, person__is_active=True)
        print(f"   - {p.name} (ID: {p.id}): {encodings.count()} encodage(s)")
        for e in encodings:
            encoding_array = e.get_encoding_array()
            dims = len(encoding_array) if encoding_array is not None else 0
            print(f"      Type: {e.encoding_type}, Dimensions: {dims}")
else:
    print("   ❌ Aucune personne autorisée enregistrée!")
    print("   Exécutez: python scripts/register_my_face.py")

# 2. Vérifier le seuil de reconnaissance
print("\n2. Configuration du seuil de reconnaissance:")
threshold = SystemConfig.get_config('private_zone_face_recognition_threshold', 0.3)
print(f"   Seuil configuré: {threshold}")
print(f"   Seuil utilisé par le service: {face_recognition_service.threshold}")

# 3. Charger les encodages
print("\n3. Chargement des encodages...")
face_recognition_service.load_encodings()
known_count = len(face_recognition_service._encodings_cache) if face_recognition_service._encodings_cache else 0
print(f"   Encodages chargés: {known_count}")

if known_count == 0:
    print("   ❌ Aucun encodage chargé!")
    sys.exit(1)

# 4. Test de similarité interne (entre encodages de la même personne)
print("\n4. Test de similarité interne (entre vos encodages):")
if persons.exists():
    person = persons.first()
    person_encodings = FaceEncoding.objects.filter(person=person, person__is_active=True)
    encodings_list = []
    for e in person_encodings:
        enc_array = e.get_encoding_array()
        if enc_array is not None and len(enc_array) > 0:
            enc_array = np.array(enc_array, dtype=np.float32)
            enc_array = enc_array / np.linalg.norm(enc_array)
            encodings_list.append(enc_array)
    
    if len(encodings_list) >= 2:
        # Comparer le premier avec les autres
        base_encoding = encodings_list[0]
        similarities = []
        for i in range(1, min(5, len(encodings_list))):  # Comparer avec les 4 premiers autres
            similarity = np.dot(base_encoding, encodings_list[i])
            similarities.append(similarity)
        
        avg_similarity = np.mean(similarities)
        min_similarity = np.min(similarities)
        max_similarity = np.max(similarities)
        
        print(f"   Similarité moyenne entre vos encodages: {avg_similarity:.4f}")
        print(f"   Similarité minimale: {min_similarity:.4f}")
        print(f"   Similarité maximale: {max_similarity:.4f}")
        threshold_float = float(threshold) if isinstance(threshold, str) else threshold
        print(f"   Seuil actuel: {threshold_float:.4f}")
        
        if min_similarity < threshold:
            print(f"   ⚠️ ATTENTION: Certains de vos encodages ont une similarité < seuil!")
            print(f"      Cela peut expliquer pourquoi vous n'êtes pas reconnu.")
            print(f"      Recommandation: Réenregistrez votre visage avec plus de variété")
        else:
            print(f"   ✅ Tous vos encodages sont cohérents (similarité >= seuil)")

# 5. Vérifier la logique de reconnaissance dans intelligence_engine
print("\n5. Vérification de la logique dans intelligence_engine:")
from backend.intelligence_engine import security_intelligence_engine
br = security_intelligence_engine.business_rules
print(f"   Seuil de reconnaissance utilisé: {br.face_recognition_threshold}")
print(f"   Service de reconnaissance disponible: {face_recognition_service is not None}")

# 6. Recommandations
print("\n6. Recommandations:")
if threshold > 0.5:
    print(f"   ⚠️ Le seuil ({threshold}) est assez élevé.")
    print(f"      Si vous n'êtes pas reconnu, essayez de réduire le seuil à 0.3 ou 0.4")
elif threshold < 0.2:
    print(f"   ⚠️ Le seuil ({threshold}) est très bas.")
    print(f"      Cela peut causer des faux positifs (reconnaissance d'inconnus)")
else:
    print(f"   ✅ Le seuil ({threshold}) semble raisonnable")

print("\n" + "=" * 70)
