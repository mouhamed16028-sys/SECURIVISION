"""
Script pour enregistrer des visages via webcam
"""
import cv2
import numpy as np
import os
import sys
from pathlib import Path

# Configuration Django
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')

import django
django.setup()

from cameras.models import AuthorizedPerson, FaceEncoding
from backend.face_recognition_service import face_recognition_service


def capture_face_samples(person_name, employee_id=None, num_samples=5):
    """
    Capture des échantillons de visage via webcam
    """
    print(f"Capture d'échantillons pour {person_name}...")
    
    # Créer ou récupérer la personne
    person, created = AuthorizedPerson.objects.get_or_create(
        name=person_name,
        defaults={'employee_id': employee_id, 'is_active': True}
    )
    
    if created:
        print(f"Personne créée: {person}")
    else:
        print(f"Personne existante: {person}")
    
    # Ouvrir la webcam
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Erreur: Impossible d'ouvrir la webcam")
        return
    
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
    )
    
    samples_collected = 0
    
    print("Appuyez sur 's' pour capturer un échantillon, 'q' pour quitter")
    
    while samples_collected < num_samples:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Détecter les visages
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.3, 5)
        
        # Afficher le frame avec rectangle
        display_frame = frame.copy()
        for (x, y, w, h) in faces:
            cv2.rectangle(display_frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            cv2.putText(display_frame, f'Echantillon {samples_collected+1}/{num_samples}', 
                       (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
        
        cv2.imshow(f"Capture pour {person_name}", display_frame)
        
        key = cv2.waitKey(1) & 0xFF
        
        if key == ord('s') and len(faces) > 0:
            # Capturer le visage
            x, y, w, h = faces[0]
            face_img = frame[y:y+h, x:x+w]
            face_resized = cv2.resize(face_img, (160, 160))
            
            # Générer l'embedding (simulé pour l'instant)
            # TODO: Utiliser un vrai modèle FaceNet
            from backend.face_detector import FaceDetector
            detector = FaceDetector()
            embedding = detector.get_face_embedding(face_resized)
            
            if embedding:
                # Sauvegarder
                face_recognition_service.add_face_encoding(person, embedding)
                samples_collected += 1
                print(f"Échantillon {samples_collected}/{num_samples} capturé")
            else:
                print("Erreur: Impossible de générer l'embedding")
        
        elif key == ord('q'):
            break
    
    cap.release()
    cv2.destroyAllWindows()
    print(f"Capture terminée. {samples_collected} échantillons collectés.")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Enregistrer des visages pour reconnaissance faciale')
    parser.add_argument('--name', required=True, help='Nom de la personne')
    parser.add_argument('--employee-id', help='Matricule de la personne')
    parser.add_argument('--samples', type=int, default=5, help='Nombre d\'échantillons à capturer')
    
    args = parser.parse_args()
    
    capture_face_samples(args.name, args.employee_id, args.samples)






