import cv2
import numpy as np
import logging
from typing import Optional, Dict, List
import os

logger = logging.getLogger(__name__)

# Import MTCNN avec gestion d'erreur
try:
    from mtcnn import MTCNN
    MTCNN_AVAILABLE = True
except ImportError:
    MTCNN_AVAILABLE = False
    # Message en DEBUG pour éviter le spam (affiché une seule fois au chargement du module)
    logger.debug("MTCNN non disponible. Installer avec: pip install mtcnn (utilise Haar Cascade en fallback)")


class FaceDetector:
    """Détecteur de visages intégré au pipeline YOLO avec MTCNN"""
    
    def __init__(self, use_mtcnn: bool = True):
        """
        Initialise le détecteur de visages
        use_mtcnn: True pour MTCNN (recommandé), False pour Haar Cascade
        """
        self.use_mtcnn = use_mtcnn and MTCNN_AVAILABLE
        self.mtcnn_detector = None
        self.face_cascade = None
        
        if self.use_mtcnn:
            try:
                self.mtcnn_detector = MTCNN()
                logger.info("Détecteur MTCNN initialisé")
            except Exception as e:
                logger.error(f"Erreur initialisation MTCNN: {e}")
                self.use_mtcnn = False
        
        # Fallback vers Haar Cascade si MTCNN n'est pas disponible
        if not self.use_mtcnn:
            try:
                self.face_cascade = cv2.CascadeClassifier(
                    cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
                )
                logger.debug("Détecteur Haar Cascade initialisé (fallback)")
            except Exception as e:
                logger.error(f"Erreur initialisation détecteur visages: {e}")
                self.face_cascade = None
    
    def extract_face_from_yolo(self, yolo_frame: np.ndarray, yolo_detection: Dict) -> Optional[np.ndarray]:
        """
        Extrait le visage à partir d'une détection YOLO avec MTCNN ou Haar Cascade
        
        Args:
            yolo_frame: Image complète du frame YOLO
            yolo_detection: Dictionnaire de détection YOLO (avec bbox)
        
        Returns:
            Image du visage extrait ou None
        """
        try:
            # Récupérer la bounding box YOLO
            # Support de deux formats:
            # 1. Liste [x1, y1, x2, y2]
            # 2. Dictionnaire {'x': x, 'y': y, 'width': w, 'height': h} ou {'bbox_x': x, 'bbox_y': y, 'bbox_width': w, 'bbox_height': h}
            bbox = yolo_detection.get('bbox', {})
            
            # Format dictionnaire
            if isinstance(bbox, dict):
                # Format {'x': x, 'y': y, 'width': w, 'height': h}
                if 'x' in bbox and 'y' in bbox and 'width' in bbox and 'height' in bbox:
                    x1 = int(bbox['x'])
                    y1 = int(bbox['y'])
                    x2 = int(bbox['x'] + bbox['width'])
                    y2 = int(bbox['y'] + bbox['height'])
                # Format {'bbox_x': x, 'bbox_y': y, 'bbox_width': w, 'bbox_height': h}
                elif 'bbox_x' in bbox and 'bbox_y' in bbox and 'bbox_width' in bbox and 'bbox_height' in bbox:
                    x1 = int(bbox['bbox_x'])
                    y1 = int(bbox['bbox_y'])
                    x2 = int(bbox['bbox_x'] + bbox['bbox_width'])
                    y2 = int(bbox['bbox_y'] + bbox['bbox_height'])
                else:
                    logger.warning(f"Format de bbox non reconnu: {bbox}")
                    return None
            # Format liste [x1, y1, x2, y2]
            elif isinstance(bbox, (list, tuple)) and len(bbox) == 4:
                x1, y1, x2, y2 = map(int, bbox)
            else:
                logger.warning(f"Format de bbox invalide: {bbox}")
                return None
            
            # Vérifier les limites de l'image
            h, w = yolo_frame.shape[:2]
            x1 = max(0, min(x1, w))
            y1 = max(0, min(y1, h))
            x2 = max(0, min(x2, w))
            y2 = max(0, min(y2, h))
            
            if x2 <= x1 or y2 <= y1:
                return None
            
            person_roi = yolo_frame[y1:y2, x1:x2]
            
            if person_roi.size == 0:
                logger.warning(f"Région YOLO vide: x1={x1}, y1={y1}, x2={x2}, y2={y2}, frame_shape={yolo_frame.shape}")
                return None
            
            # Vérifier que la région a une taille minimale
            roi_h, roi_w = person_roi.shape[:2]
            if roi_h < 30 or roi_w < 30:
                logger.warning(f"Région YOLO trop petite: {roi_w}x{roi_h}")
                return None
            
            logger.debug(f"Extraction visage depuis région YOLO: {roi_w}x{roi_h} pixels")
            
            # Utiliser MTCNN si disponible
            if self.use_mtcnn and self.mtcnn_detector:
                try:
                    faces = self.mtcnn_detector.detect_faces(person_roi)
                    
                    if len(faces) == 0:
                        logger.warning(f"MTCNN: Aucun visage détecté dans la bounding box YOLO ({roi_w}x{roi_h})")
                        # Essayer de détecter dans toute l'image si la région YOLO ne contient pas de visage
                        logger.info("Tentative de détection dans toute l'image...")
                        faces_full = self.mtcnn_detector.detect_faces(yolo_frame)
                        if len(faces_full) > 0:
                            # Trouver le visage le plus proche de la région YOLO
                            best_face = None
                            min_distance = float('inf')
                            roi_center_x = x1 + (x2 - x1) // 2
                            roi_center_y = y1 + (y2 - y1) // 2
                            
                            for face in faces_full:
                                fx, fy, fw, fh = face['box']
                                face_center_x = fx + fw // 2
                                face_center_y = fy + fh // 2
                                distance = ((face_center_x - roi_center_x) ** 2 + (face_center_y - roi_center_y) ** 2) ** 0.5
                                
                                if distance < min_distance:
                                    min_distance = distance
                                    best_face = face
                            
                            if best_face and min_distance < max(roi_w, roi_h) * 0.5:  # Visage proche de la région YOLO
                                logger.info(f"✅ Visage trouvé dans l'image complète (distance: {min_distance:.1f}px)")
                                fx, fy, fw, fh = best_face['box']
                                fx, fy = max(0, fx), max(0, fy)
                                fw, fh = min(fw, yolo_frame.shape[1] - fx), min(fh, yolo_frame.shape[0] - fy)
                                face = yolo_frame[fy:fy+fh, fx:fx+fw]
                                face_resized = cv2.resize(face, (160, 160))
                                return face_resized
                            else:
                                logger.warning("Aucun visage proche de la région YOLO trouvé dans l'image complète")
                        return None
                except Exception as e:
                    logger.error(f"Erreur MTCNN: {e}")
                    return None
                
                # Prendre le visage avec la plus haute confiance
                best_face = max(faces, key=lambda x: x['confidence'])
                
                # Récupérer les coordonnées du visage
                fx, fy, fw, fh = best_face['box']
                
                # Ajuster les coordonnées (MTCNN peut donner des valeurs négatives)
                fx, fy = max(0, fx), max(0, fy)
                fw, fh = min(fw, person_roi.shape[1] - fx), min(fh, person_roi.shape[0] - fy)
                
                if fw <= 0 or fh <= 0:
                    return None
                
                # Extraire le visage
                face = person_roi[fy:fy+fh, fx:fx+fw]
                
            # Fallback vers Haar Cascade
            elif self.face_cascade:
                gray = cv2.cvtColor(person_roi, cv2.COLOR_BGR2GRAY)
                # Améliorer le contraste pour une meilleure détection
                gray = cv2.equalizeHist(gray)
                
                faces = self.face_cascade.detectMultiScale(
                    gray,
                    scaleFactor=1.1,
                    minNeighbors=5,
                    minSize=(30, 30)
                )
                
                if len(faces) == 0:
                    logger.warning(f"Haar Cascade: Aucun visage détecté dans la bounding box YOLO ({roi_w}x{roi_h})")
                    # Essayer de détecter dans toute l'image si la région YOLO ne contient pas de visage
                    logger.info("Tentative de détection dans toute l'image avec Haar Cascade...")
                    gray_full = cv2.cvtColor(yolo_frame, cv2.COLOR_BGR2GRAY)
                    gray_full = cv2.equalizeHist(gray_full)
                    faces_full = self.face_cascade.detectMultiScale(
                        gray_full,
                        scaleFactor=1.1,
                        minNeighbors=5,
                        minSize=(30, 30)
                    )
                    
                    if len(faces_full) > 0:
                        # Trouver le visage le plus proche de la région YOLO
                        best_face = None
                        min_distance = float('inf')
                        roi_center_x = x1 + (x2 - x1) // 2
                        roi_center_y = y1 + (y2 - y1) // 2
                        
                        for (fx, fy, fw, fh) in faces_full:
                            face_center_x = fx + fw // 2
                            face_center_y = fy + fh // 2
                            distance = ((face_center_x - roi_center_x) ** 2 + (face_center_y - roi_center_y) ** 2) ** 0.5
                            
                            if distance < min_distance:
                                min_distance = distance
                                best_face = (fx, fy, fw, fh)
                        
                        if best_face and min_distance < max(roi_w, roi_h) * 0.5:  # Visage proche de la région YOLO
                            logger.info(f"✅ Visage trouvé dans l'image complète avec Haar (distance: {min_distance:.1f}px)")
                            fx, fy, fw, fh = best_face
                            face = yolo_frame[fy:fy+fh, fx:fx+fw]
                            face_resized = cv2.resize(face, (160, 160))
                            return face_resized
                        else:
                            logger.warning("Aucun visage proche de la région YOLO trouvé dans l'image complète")
                    return None
                
                # Prendre le plus grand visage
                faces = sorted(faces, key=lambda x: x[2]*x[3], reverse=True)
                fx, fy, fw, fh = faces[0]
                
                # Extraire le visage
                face = person_roi[fy:fy+fh, fx:fx+fw]
            else:
                return None
            
            # Redimensionner pour uniformité
            face_resized = cv2.resize(face, (160, 160))
            
            return face_resized
            
        except Exception as e:
            logger.error(f"Erreur extraction visage: {e}")
            return None
    
    def get_face_embedding(self, face_image: np.ndarray) -> Optional[List[float]]:
        """
        Génère l'embedding facial amélioré avec LBP, HOG et features de texture
        Compatible avec les embeddings générés par register_my_face.py
        """
        try:
            # Redimensionner à une taille standard
            face_resized = cv2.resize(face_image, (128, 128))
            
            # Convertir en niveaux de gris
            if len(face_resized.shape) == 3:
                gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
            else:
                gray = face_resized
            
            # Appliquer égalisation d'histogramme
            gray = cv2.equalizeHist(gray)
            
            # Méthode 1: LBP (Local Binary Pattern)
            lbp = self._compute_lbp(gray)
            lbp_hist = cv2.calcHist([lbp], [0], None, [256], [0, 256])
            lbp_hist_norm = lbp_hist.flatten() / (lbp_hist.sum() + 1e-7)
            
            # Méthode 2: HOG simplifié
            hog_features = self._compute_hog_simple(gray)
            
            # Méthode 3: Features de texture
            texture_features = self._compute_texture_features(gray)
            
            # Combiner toutes les features
            combined_features = np.concatenate([
                lbp_hist_norm,      # 256 dimensions
                hog_features,       # 36 dimensions
                texture_features    # 8 dimensions
            ])
            
            # Étendre à 512 dimensions pour compatibilité
            target_dim = 512
            current_dim = len(combined_features)
            
            if current_dim < target_dim:
                repeat_factor = target_dim // current_dim
                remainder = target_dim % current_dim
                embedding = np.tile(combined_features, repeat_factor)
                embedding = np.concatenate([embedding, combined_features[:remainder]])
            else:
                embedding = combined_features[:target_dim]
            
            # Normaliser le vecteur
            norm = np.linalg.norm(embedding)
            if norm > 0:
                embedding = embedding / norm
            
            return embedding.tolist()
            
        except Exception as e:
            logger.error(f"Erreur génération embedding: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _compute_lbp(self, image):
        """Calcule le Local Binary Pattern"""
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
        cell_size = 8
        h, w = image.shape
        cells_y = h // cell_size
        cells_x = w // cell_size
        
        # Calculer les gradients
        grad_x = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
        magnitude = np.sqrt(grad_x**2 + grad_y**2)
        angle = np.arctan2(grad_y, grad_x) * 180 / np.pi
        angle = (angle + 360) % 360
        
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
                
                hist = np.zeros(bins)
                bin_width = 360 / bins
                
                for i in range(cell_mag.shape[0]):
                    for j in range(cell_mag.shape[1]):
                        bin_idx = int(cell_angle[i, j] / bin_width) % bins
                        hist[bin_idx] += cell_mag[i, j]
                
                hist = hist / (np.linalg.norm(hist) + 1e-7)
                hog_features.extend(hist)
        
        return np.array(hog_features[:36])
    
    def _compute_texture_features(self, image):
        """Calcule des features de texture basiques"""
        mean = np.mean(image)
        std = np.std(image)
        
        try:
            from scipy import stats
            skewness = stats.skew(image.flatten())
            kurtosis = stats.kurtosis(image.flatten())
        except:
            skewness = 0
            kurtosis = 0
        
        hist = cv2.calcHist([image], [0], None, [256], [0, 256])
        hist_norm = hist.flatten() / (hist.sum() + 1e-7)
        entropy = -np.sum(hist_norm * np.log(hist_norm + 1e-7))
        contrast = np.var(image)
        
        return np.array([
            mean / 255.0,
            std / 255.0,
            (skewness + 3) / 6.0,
            (kurtosis + 3) / 6.0,
            entropy / 8.0,
            contrast / (255.0**2),
            np.median(image) / 255.0,
            np.percentile(image, 75) / 255.0
        ])

