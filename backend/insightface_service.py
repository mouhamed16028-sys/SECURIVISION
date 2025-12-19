"""
Service InsightFace pour détection et reconnaissance faciale
Alternative moderne à FaceNet
"""
import cv2
import numpy as np
import logging
from typing import Optional, List, Dict
import os

logger = logging.getLogger(__name__)

# Import InsightFace avec gestion d'erreur
try:
    import insightface
    from insightface.app import FaceAnalysis
    INSIGHTFACE_AVAILABLE = True
except ImportError:
    INSIGHTFACE_AVAILABLE = False
    # Message en DEBUG pour éviter le spam (affiché une seule fois au chargement du module)
    logger.debug("InsightFace non disponible. Installer avec: pip install insightface (utilise FaceDetector en fallback)")


class InsightFaceService:
    """Service InsightFace pour détection et reconnaissance"""
    
    def __init__(self, model_name: str = 'buffalo_l'):
        """
        Initialise InsightFace avec le modèle spécifié
        Options: buffalo_l, buffalo_m, buffalo_s, antelopev2
        """
        if not INSIGHTFACE_AVAILABLE:
            logger.debug("InsightFace non disponible (utilise FaceDetector en fallback)")
            self.app = None
            return
        
        try:
            # Initialiser FaceAnalysis
            self.app = FaceAnalysis(name=model_name)
            # Préparer avec CPU (ctx_id=-1) ou GPU (ctx_id=0)
            self.app.prepare(ctx_id=-1, det_size=(640, 640))
            logger.info(f"InsightFace initialisé avec modèle {model_name}")
            
            # Seuil de similarité
            self.similarity_threshold = 0.6
            
        except Exception as e:
            logger.error(f"Erreur initialisation InsightFace: {e}")
            self.app = None
    
    def extract_faces(self, image: np.ndarray) -> List[Dict]:
        """Détecte et extrait tous les visages d'une image"""
        if self.app is None:
            return []
        
        try:
            faces = self.app.get(image)
            
            results = []
            for face in faces:
                # Récupérer l'embedding
                embedding = face.embedding
                
                # Récupérer la bounding box
                bbox = face.bbox.astype(int)
                
                # Récupérer les landmarks (points du visage)
                landmarks = face.kps if hasattr(face, 'kps') else None
                
                results.append({
                    'embedding': embedding.tolist(),
                    'bbox': bbox.tolist(),
                    'landmarks': landmarks.tolist() if landmarks is not None else [],
                    'confidence': float(face.det_score) if hasattr(face, 'det_score') else 1.0,
                    'gender': face.sex if hasattr(face, 'sex') else None,
                    'age': face.age if hasattr(face, 'age') else None
                })
            
            logger.info(f"{len(results)} visage(s) détecté(s)")
            return results
            
        except Exception as e:
            logger.error(f"Erreur extraction visages InsightFace: {e}")
            return []
    
    def extract_face_from_yolo(self, yolo_frame: np.ndarray, yolo_detection: Dict) -> Optional[Dict]:
        """
        Extrait un visage spécifique depuis une détection YOLO
        """
        if self.app is None:
            return None
        
        try:
            # Récupérer la région de la personne
            bbox = yolo_detection.get('bbox', [])
            if len(bbox) != 4:
                return None
            
            x1, y1, x2, y2 = map(int, bbox)
            
            # Vérifier les limites de l'image
            h, w = yolo_frame.shape[:2]
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(w, x2), min(h, y2)
            
            if x2 <= x1 or y2 <= y1:
                return None
            
            # Extraire la région
            person_roi = yolo_frame[y1:y2, x1:x2]
            
            if person_roi.size == 0:
                return None
            
            # Détecter les visages dans la région
            faces = self.extract_faces(person_roi)
            
            if not faces:
                return None
            
            # Prendre le visage avec la plus haute confiance
            best_face = max(faces, key=lambda x: x['confidence'])
            
            # Ajuster les coordonnées de la bbox pour l'image complète
            face_bbox = best_face['bbox']
            adjusted_bbox = [
                face_bbox[0] + x1,
                face_bbox[1] + y1,
                face_bbox[2] + x1,
                face_bbox[3] + y1
            ]
            
            return {
                'embedding': best_face['embedding'],
                'bbox': adjusted_bbox,
                'landmarks': best_face['landmarks'],
                'confidence': best_face['confidence'],
                'face_detected': True
            }
            
        except Exception as e:
            logger.error(f"Erreur extract_face_from_yolo InsightFace: {e}")
            return None
    
    def compare_faces(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calcule la similarité cosinus entre deux embeddings"""
        try:
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            # Normalisation L2
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            vec1 = vec1 / norm1
            vec2 = vec2 / norm2
            
            # Similarité cosinus
            similarity = np.dot(vec1, vec2)
            
            return float(similarity)
            
        except Exception as e:
            logger.error(f"Erreur comparaison visages: {e}")
            return 0.0


# Instance globale InsightFace
insightface_service = None

def get_insightface_service(model_name: str = 'buffalo_l'):
    """Singleton pour InsightFace"""
    global insightface_service
    if insightface_service is None:
        insightface_service = InsightFaceService(model_name)
    return insightface_service






