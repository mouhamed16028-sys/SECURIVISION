"""
Script pour ajouter des encodages faciaux OpenCV à une personne autorisée
Utilisation: python manage.py shell < scripts/add_face_encoding_opencv.py
Ou: python manage.py runscript add_face_encoding_opencv
"""
import os
import sys
import django
import cv2
import json
import numpy as np

# Configuration Django
if __name__ == "__main__":
    # Ajouter le chemin du projet
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')
    django.setup()

from cameras.models import AuthorizedPerson, FaceEncoding


def add_face_encoding_from_image(image_path: str, person_name: str = None, person_id: int = None):
    """
    Ajoute un encodage facial OpenCV depuis une image
    
    Args:
        image_path: Chemin vers l'image (jpg, png, etc.)
        person_name: Nom de la personne (optionnel si person_id fourni)
        person_id: ID de la personne (optionnel si person_name fourni)
    """
    # Charger l'image
    if not os.path.exists(image_path):
        print(f"❌ Erreur: Fichier non trouvé: {image_path}")
        return False
    
    image = cv2.imread(image_path)
    if image is None:
        print(f"❌ Erreur: Impossible de charger l'image: {image_path}")
        return False
    
    # Convertir en niveaux de gris
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Détecter le visage
    cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    face_cascade = cv2.CascadeClassifier(cascade_path)
    
    if face_cascade.empty():
        print(f"❌ Erreur: Impossible de charger le cascade classifier")
        return False
    
    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
    
    if len(faces) == 0:
        print(f"❌ Aucun visage détecté dans l'image: {image_path}")
        print("💡 Astuce: Assurez-vous que la photo montre clairement un visage")
        return False
    
    # Prendre le plus grand visage
    x, y, w, h = max(faces, key=lambda x: x[2] * x[3])
    face_roi = gray[y:y+h, x:x+w]
    
    # Redimensionner à 100x100 (taille standard pour LBPH)
    face_roi = cv2.resize(face_roi, (100, 100))
    
    print(f"✅ Visage détecté et extrait: {w}x{h} pixels")
    
    # Récupérer la personne
    if person_id:
        try:
            person = AuthorizedPerson.objects.get(id=person_id)
        except AuthorizedPerson.DoesNotExist:
            print(f"❌ Erreur: Personne avec ID {person_id} non trouvée")
            return False
    elif person_name:
        try:
            person = AuthorizedPerson.objects.get(name=person_name)
        except AuthorizedPerson.DoesNotExist:
            print(f"❌ Erreur: Personne '{person_name}' non trouvée")
            print("💡 Personnes disponibles:")
            for p in AuthorizedPerson.objects.all():
                print(f"   - {p.name} (ID: {p.id})")
            return False
        except AuthorizedPerson.MultipleObjectsReturned:
            print(f"⚠️ Plusieurs personnes trouvées avec le nom '{person_name}'")
            persons = AuthorizedPerson.objects.filter(name=person_name)
            for p in persons:
                print(f"   - {p.name} (ID: {p.id})")
            print("💡 Utilisez person_id pour spécifier la bonne personne")
            return False
    else:
        print("❌ Erreur: Fournir soit person_name soit person_id")
        return False
    
    # Convertir en JSON
    face_array = face_roi.tolist()
    encoding_json = json.dumps(face_array)
    
    # Créer l'encodage
    face_encoding = FaceEncoding.objects.create(
        person=person,
        encoding=encoding_json,
        encoding_type='opencv_lbph'
    )
    
    print(f"✅ Encodage créé avec succès pour {person.name} (ID: {face_encoding.id})")
    print(f"   Image: {image_path}")
    print(f"   Taille visage: 100x100 pixels")
    print(f"   Type: opencv_lbph")
    
    return True


def list_authorized_persons():
    """Liste toutes les personnes autorisées"""
    persons = AuthorizedPerson.objects.filter(is_active=True)
    
    if not persons.exists():
        print("ℹ️ Aucune personne autorisée active")
        return
    
    print("📋 Personnes autorisées:")
    for person in persons:
        encodings_count = FaceEncoding.objects.filter(person=person).count()
        print(f"   - {person.name} (ID: {person.id}) - {encodings_count} encodage(s)")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python add_face_encoding_opencv.py <image_path> [person_name|person_id]")
        print("\nExemples:")
        print("  python add_face_encoding_opencv.py photo.jpg 'Jean Dupont'")
        print("  python add_face_encoding_opencv.py photo.jpg 1")
        print("\nPersonnes disponibles:")
        list_authorized_persons()
        sys.exit(1)
    
    image_path = sys.argv[1]
    
    if len(sys.argv) >= 3:
        arg = sys.argv[2]
        if arg.isdigit():
            person_id = int(arg)
            add_face_encoding_from_image(image_path, person_id=person_id)
        else:
            person_name = arg
            add_face_encoding_from_image(image_path, person_name=person_name)
    else:
        print("❌ Erreur: Fournir le nom ou l'ID de la personne")
        list_authorized_persons()
        sys.exit(1)





