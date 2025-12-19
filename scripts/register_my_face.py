#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Enregistrement spécifique pour MOI (Mouhamed DIOP)
"""
import sys
import os
import io

# Configuration encodage pour Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

import cv2
import numpy as np
import json
import time
from datetime import datetime
import logging

from cameras.models import AuthorizedPerson, FaceEncoding
from backend.insightface_service import get_insightface_service
from backend.face_recognition_service import face_recognition_service
from backend.face_detector import FaceDetector

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MyFaceRegistrar:
    """Enregistre MON visage spécifiquement"""
    
    def __init__(self):
        self.service = get_insightface_service()
        # Fallback: utiliser FaceDetector si InsightFace n'est pas disponible
        self.face_detector = None
        if self.service.app is None:
            try:
                self.face_detector = FaceDetector(use_mtcnn=True)
                # Ne pas afficher de message, le système fonctionne avec le fallback
            except Exception as e:
                print(f"ERREUR: FaceDetector non disponible: {e}")
        
        self.MY_INFO = {
            'name': 'Mouhamed DIOP',
            'email': 'mouhamed.DIOP@emines.um6p.ma',
            'employee_id': 'UM6P001',
            'department': 'Administration'
        }
    
    def register_my_face(self, num_samples=10):
        """Capture et enregistre MON visage"""
        print("=" * 60)
        print(f"ENREGISTREMENT VISAGE: {self.MY_INFO['name']}")
        print("=" * 60)
        
        # 1. Créer ou récupérer mon profil
        me = self._get_or_create_my_profile()
        print(f"✅ Profil: {me.name} (ID: {me.id})")
        
        # 2. Capturer des échantillons
        print(f"\n📸 Capture de {num_samples} échantillons...")
        print("Instructions:")
        print("1. Placez-vous face à la webcam")
        print("2. Bougez légèrement (gauche, droite, haut, bas)")
        print("3. Appuyez sur 's' pour capturer")
        print("4. Appuyez sur 'q' pour terminer")
        print("-" * 40)
        
        samples = self._capture_samples(num_samples)
        
        if not samples:
            print("❌ Aucun échantillon capturé")
            return False
        
        # 3. Enregistrer les encodings
        print(f"\n💾 Enregistrement des {len(samples)} encodings...")
        saved_count = self._save_encodings(me, samples)
        
        # 4. Vérifier l'enregistrement
        print(f"\n🔍 Vérification de l'enregistrement...")
        verification = self._verify_registration(me)
        
        # 5. Résumé
        self._print_summary(me, saved_count, verification)
        
        return saved_count > 0
    
    def _get_or_create_my_profile(self):
        """Crée ou récupère mon profil dans la base"""
        try:
            # Chercher si j'existe déjà
            person, created = AuthorizedPerson.objects.get_or_create(
                name=self.MY_INFO['name'],
                defaults={
                    'employee_id': self.MY_INFO['employee_id'],
                    'department': self.MY_INFO['department'],
                    'is_active': True
                }
            )
            
            if created:
                print(f"🆕 Nouveau profil créé: {person.name}")
            else:
                print(f"📁 Profil existant trouvé: {person.name}")
                
                # Mettre à jour les infos si nécessaire
                update_needed = False
                if person.employee_id != self.MY_INFO['employee_id']:
                    person.employee_id = self.MY_INFO['employee_id']
                    update_needed = True
                if person.department != self.MY_INFO['department']:
                    person.department = self.MY_INFO['department']
                    update_needed = True
                
                if update_needed:
                    person.save()
                    print("📝 Profil mis à jour")
            
            return person
            
        except Exception as e:
            print(f"❌ Erreur création profil: {e}")
            raise
    
    def _capture_samples(self, num_samples):
        """Capture des échantillons via webcam"""
        # Vérifier si un service est disponible
        if self.service.app is None and self.face_detector is None:
            print("❌ Aucun service de détection faciale disponible")
            print("💡 Options:")
            print("   1. Installer InsightFace: pip install insightface")
            print("   2. Installer MTCNN: pip install mtcnn")
            return []
        
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            print("❌ Impossible d'ouvrir la webcam")
            return []
        
        # Configurer la webcam
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        samples = []
        sample_count = 0
        
        print(f"\n🎥 Webcam activée. Capture en cours...")
        
        while sample_count < num_samples:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Afficher le feed
            display = frame.copy()
            
            # Détecter les visages
            faces = []
            if self.service.app is not None:
                # Utiliser InsightFace
                faces = self.service.extract_faces(frame)
            elif self.face_detector is not None:
                # Utiliser FaceDetector (MTCNN ou Haar Cascade)
                faces = self._detect_faces_with_fallback(frame)
            
            # Dessiner les rectangles et infos
            for face in faces:
                bbox = face['bbox']
                x1, y1, x2, y2 = int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])
                cv2.rectangle(display, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # Afficher la confiance
                conf = face.get('confidence', 0.9)
                cv2.putText(display, f"Conf: {conf:.2f}", 
                          (x1, y1-10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # Afficher le compteur
            cv2.putText(display, f"Echantillon {sample_count+1}/{num_samples}", 
                      (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Instructions
            cv2.putText(display, "'s'=capturer, 'q'=quitter", 
                      (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
            
            cv2.imshow(f"Enregistrement: {self.MY_INFO['name']}", display)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('s'):
                if faces:
                    # Prendre le visage avec la plus haute confiance
                    best_face = max(faces, key=lambda x: x.get('confidence', 0))
                    
                    conf = best_face.get('confidence', 0.9)
                    min_conf = 0.5 if self.service.app is None else 0.8  # Seuil plus bas pour fallback
                    
                    if conf > min_conf:
                        # Générer l'embedding si pas déjà présent
                        if 'embedding' not in best_face:
                            embedding = self._generate_embedding_fallback(frame, best_face['bbox'])
                            if embedding:
                                best_face['embedding'] = embedding
                            else:
                                print("⚠️ Impossible de générer l'embedding")
                                continue
                        
                        samples.append({
                            'image': frame,
                            'embedding': best_face['embedding'],
                            'bbox': best_face['bbox'],
                            'confidence': conf
                        })
                        sample_count += 1
                        print(f"✅ Échantillon {sample_count}/{num_samples} capturé (conf: {conf:.2f})")
                        
                        # Flash vert pour confirmation
                        flash_frame = frame.copy()
                        cv2.rectangle(flash_frame, (0, 0), (640, 480), (0, 255, 0), 30)
                        cv2.imshow(f"Enregistrement: {self.MY_INFO['name']}", flash_frame)
                        cv2.waitKey(200)
                    else:
                        print(f"⚠️ Confiance trop faible: {conf:.2f} (<{min_conf})")
                else:
                    print("⚠️ Aucun visage détecté")
            
            elif key == ord('q'):
                print("⏹️ Capture interrompue")
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        return samples
    
    def _detect_faces_with_fallback(self, frame):
        """Détecte les visages avec FaceDetector (fallback)"""
        faces = []
        
        if self.face_detector is None:
            return faces
        
        try:
            # Utiliser MTCNN ou Haar Cascade
            if self.face_detector.use_mtcnn and self.face_detector.mtcnn_detector:
                # MTCNN
                detected = self.face_detector.mtcnn_detector.detect_faces(frame)
                for face in detected:
                    x, y, w, h = face['box']
                    faces.append({
                        'bbox': [x, y, x+w, y+h],
                        'confidence': face['confidence'],
                        'keypoints': face.get('keypoints', {})
                    })
            elif self.face_detector.face_cascade:
                # Haar Cascade
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                detected = self.face_detector.face_cascade.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
                )
                for (x, y, w, h) in detected:
                    faces.append({
                        'bbox': [x, y, x+w, y+h],
                        'confidence': 0.85  # Confiance par défaut pour Haar
                    })
        except Exception as e:
            logger.error(f"Erreur détection visage (fallback): {e}")
        
        return faces
    
    def _generate_embedding_fallback(self, frame, bbox):
        """Génère un embedding amélioré depuis le visage détecté avec LBP et HOG"""
        try:
            x1, y1, x2, y2 = map(int, bbox)
            h, w = frame.shape[:2]
            
            # Ajuster les limites
            x1 = max(0, min(x1, w))
            y1 = max(0, min(y1, h))
            x2 = max(0, min(x2, w))
            y2 = max(0, min(y2, h))
            
            if x2 <= x1 or y2 <= y1:
                return None
            
            # Extraire le visage
            face_roi = frame[y1:y2, x1:x2]
            
            if face_roi.size == 0:
                return None
            
            # Redimensionner à une taille standard (plus grande pour meilleure qualité)
            face_resized = cv2.resize(face_roi, (128, 128))
            
            # Convertir en niveaux de gris
            gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
            
            # Appliquer égalisation d'histogramme pour améliorer le contraste
            gray = cv2.equalizeHist(gray)
            
            # Méthode 1: LBP (Local Binary Pattern) - meilleur pour reconnaissance faciale
            lbp = self._compute_lbp(gray)
            lbp_hist = cv2.calcHist([lbp], [0], None, [256], [0, 256])
            lbp_hist_norm = lbp_hist.flatten() / (lbp_hist.sum() + 1e-7)
            
            # Méthode 2: Histogramme de gradients (HOG simplifié)
            hog_features = self._compute_hog_simple(gray)
            
            # Méthode 3: Features de texture (co-occurrence)
            texture_features = self._compute_texture_features(gray)
            
            # Combiner toutes les features
            # LBP: 256, HOG: 36, Texture: 8 = 300 features
            combined_features = np.concatenate([
                lbp_hist_norm,      # 256 dimensions
                hog_features,       # 36 dimensions
                texture_features    # 8 dimensions
            ])
            
            # Étendre à 512 dimensions pour compatibilité
            # On répète les features de manière intelligente
            target_dim = 512
            current_dim = len(combined_features)
            
            if current_dim < target_dim:
                # Répéter et interpoler
                repeat_factor = target_dim // current_dim
                remainder = target_dim % current_dim
                embedding = np.tile(combined_features, repeat_factor)
                embedding = np.concatenate([embedding, combined_features[:remainder]])
            else:
                # Réduire par moyenne
                embedding = combined_features[:target_dim]
            
            # Normaliser le vecteur (important pour similarité cosinus)
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            
            return embedding.tolist()
            
        except Exception as e:
            logger.error(f"Erreur génération embedding fallback: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _compute_lbp(self, image):
        """Calcule le Local Binary Pattern"""
        # LBP simplifié (8 voisins)
        rows, cols = image.shape
        lbp = np.zeros_like(image)
        
        for i in range(1, rows-1):
            for j in range(1, cols-1):
                center = image[i, j]
                code = 0
                code |= (image[i-1, j-1] >= center) << 7
                code |= (image[i-1, j] >= center) << 6
                code |= (image[i-1, j+1] >= center) << 5
                code |= (image[i, j+1] >= center) << 4
                code |= (image[i+1, j+1] >= center) << 3
                code |= (image[i+1, j] >= center) << 2
                code |= (image[i+1, j-1] >= center) << 1
                code |= (image[i, j-1] >= center) << 0
                lbp[i, j] = code
        
        return lbp
    
    def _compute_hog_simple(self, image):
        """Calcule des features HOG simplifiées"""
        # Diviser l'image en cellules 8x8
        cell_size = 8
        h, w = image.shape
        cells_y = h // cell_size
        cells_x = w // cell_size
        
        # Calculer les gradients
        grad_x = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
        magnitude = np.sqrt(grad_x**2 + grad_y**2)
        angle = np.arctan2(grad_y, grad_x) * 180 / np.pi
        angle = (angle + 360) % 360  # Normaliser à 0-360
        
        # Histogramme de gradients par cellule (9 bins)
        bins = 9
        hog_features = []
        
        for cy in range(cells_y):
            for cx in range(cells_x):
                y1 = cy * cell_size
                y2 = min((cy + 1) * cell_size, h)
                x1 = cx * cell_size
                x2 = min((cx + 1) * cell_size, w)
                
                cell_mag = magnitude[y1:y2, x1:x2]
                cell_angle = angle[y1:y2, x1:x2]
                
                # Histogramme
                hist = np.zeros(bins)
                bin_width = 360 / bins
                
                for i in range(cell_mag.shape[0]):
                    for j in range(cell_mag.shape[1]):
                        bin_idx = int(cell_angle[i, j] / bin_width) % bins
                        hist[bin_idx] += cell_mag[i, j]
                
                # Normaliser
                hist = hist / (np.linalg.norm(hist) + 1e-7)
                hog_features.extend(hist)
        
        # Limiter à 36 features (4x4 cellules * 9 bins)
        return np.array(hog_features[:36])
    
    def _compute_texture_features(self, image):
        """Calcule des features de texture basiques"""
        # Statistiques de texture
        mean = np.mean(image)
        std = np.std(image)
        
        # Moments statistiques
        from scipy import stats
        try:
            skewness = stats.skew(image.flatten())
            kurtosis = stats.kurtosis(image.flatten())
        except:
            skewness = 0
            kurtosis = 0
        
        # Features de contraste et uniformité
        hist = cv2.calcHist([image], [0], None, [256], [0, 256])
        hist_norm = hist.flatten() / (hist.sum() + 1e-7)
        
        # Uniformité (entropie)
        entropy = -np.sum(hist_norm * np.log(hist_norm + 1e-7))
        
        # Contraste (variance)
        contrast = np.var(image)
        
        # Retourner 8 features
        return np.array([
            mean / 255.0,
            std / 255.0,
            (skewness + 3) / 6.0,  # Normaliser
            (kurtosis + 3) / 6.0,  # Normaliser
            entropy / 8.0,  # Normaliser (max ~8)
            contrast / (255.0**2),
            np.median(image) / 255.0,
            np.percentile(image, 75) / 255.0
        ])
    
    def _save_encodings(self, person, samples):
        """Sauvegarde les encodings dans la base"""
        saved_count = 0
        
        for i, sample in enumerate(samples):
            try:
                # Sauvegarder l'embedding
                encoding_json = json.dumps(sample['embedding'])
                
                # Déterminer le type d'encodage
                encoding_type = 'insightface' if self.service.app is not None else 'opencv_fallback'
                
                FaceEncoding.objects.create(
                    person=person,
                    encoding=encoding_json,
                    encoding_type=encoding_type
                )
                
                saved_count += 1
                
                # Optionnel: Sauvegarder l'image pour référence
                self._save_sample_image(person, sample['image'], i+1)
                
            except Exception as e:
                print(f"❌ Erreur sauvegarde échantillon {i+1}: {e}")
        
        return saved_count
    
    def _save_sample_image(self, person, image, index):
        """Sauvegarde une image de référence"""
        try:
            # Créer le répertoire si nécessaire
            media_dir = os.path.join('media', 'face_samples', str(person.id))
            os.makedirs(media_dir, exist_ok=True)
            
            # Sauvegarder l'image
            filename = f"sample_{index}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
            filepath = os.path.join(media_dir, filename)
            
            cv2.imwrite(filepath, image)
            print(f"  📸 Image {index} sauvegardée: {filepath}")
            
        except Exception as e:
            print(f"⚠️ Impossible de sauvegarder l'image {index}: {e}")
    
    def _verify_registration(self, person):
        """Vérifie que l'enregistrement a fonctionné"""
        try:
            # Compter les encodages
            encoding_count = FaceEncoding.objects.filter(person=person).count()
            
            # Recharger le cache
            face_recognition_service.load_encodings()
            
            # Tester avec une image récente (dernier échantillon)
            test_image = self._capture_test_image()
            if test_image is None:
                return {'verified': False, 'error': 'Pas d\'image test'}
            
            # Extraire l'embedding
            faces = self.service.extract_faces(test_image)
            if not faces:
                return {'verified': False, 'error': 'Pas de visage dans l\'image test'}
            
            best_face = max(faces, key=lambda x: x['confidence'])
            embedding = best_face['embedding']
            
            # Tester la reconnaissance
            recognized_person, score = face_recognition_service.recognize_face(embedding)
            
            return {
                'verified': recognized_person and recognized_person.id == person.id,
                'encoding_count': encoding_count,
                'recognition_score': score if score else 0,
                'recognized_as': recognized_person.name if recognized_person else 'Personne inconnue'
            }
            
        except Exception as e:
            return {'verified': False, 'error': str(e)}
    
    def _capture_test_image(self):
        """Capture une image rapide pour vérification"""
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            return None
        
        print("📸 Capture image test pour vérification...")
        time.sleep(1)  # Laisser le temps à la webcam
        
        ret, frame = cap.read()
        cap.release()
        
        if ret:
            print("✅ Image test capturée")
            return frame
        
        return None
    
    def _print_summary(self, person, saved_count, verification):
        """Affiche le résumé de l'enregistrement"""
        print("\n" + "=" * 60)
        print("📋 RÉSUMÉ DE L'ENREGISTREMENT")
        print("=" * 60)
        
        print(f"👤 Personne: {person.name}")
        print(f"📇 ID: {person.employee_id}")
        print(f"🏢 Département: {person.department}")
        print(f"💾 Encodages sauvegardés: {saved_count}")
        
        print("\n🔍 Vérification:")
        if verification.get('verified'):
            print(f"  ✅ SUCCÈS: Vous êtes reconnu comme '{verification['recognized_as']}'")
            print(f"  📊 Score de reconnaissance: {verification['recognition_score']:.3f}")
        else:
            print(f"  ❌ ÉCHEC: {verification.get('error', 'Raison inconnue')}")
        
        print("\n🎯 Prochaines étapes:")
        print("1. Testez avec: python tests/test_my_face_recognition.py")
        print("2. Vérifiez le dashboard: http://localhost:8000/dashboard/")
        print("3. Testez un scénario: python tests/test_scenario_with_my_face.py")
        print("=" * 60)

def main():
    """Fonction principale"""
    registrar = MyFaceRegistrar()
    
    try:
        success = registrar.register_my_face(num_samples=8)
        
        if success:
            print("\n🎉 ENREGISTREMENT RÉUSSI !")
            print("Votre visage est maintenant dans la base de données.")
            print("Testez la reconnaissance avec le script suivant.")
        else:
            print("\n⚠️ Enregistrement partiel ou échoué.")
            print("Vérifiez votre webcam et réessayez.")
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Opération annulée par l'utilisateur")
    except Exception as e:
        print(f"\n❌ Erreur fatale: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()






