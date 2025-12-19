"""
YOLO amélioré avec détection multiple et couleurs différentes par type
"""
import logging
import base64
import numpy as np
from typing import List, Dict, Optional, Tuple, Any
import cv2
from django.utils import timezone

logger = logging.getLogger(__name__)

# Import YOLO
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    YOLO = None
    logger.warning("Ultralytics YOLO non disponible")


class EnhancedYOLO:
    """
    YOLO amélioré avec :
    - Détection de +20 classes pertinentes
    - Couleurs différentes par catégorie
    - Filtrage des objets non sécuritaires
    """
    
    def __init__(self):
        """Initialise le détecteur YOLO amélioré"""
        self.model = None
        self._load_model()
        
        # Classes pertinentes pour la sécurité (étendues)
        self.security_classes = {
            # Personnes
            'person': {'color': (0, 0, 255), 'category': 'person', 'priority': 'high'},
            
            # Véhicules
            'car': {'color': (255, 0, 0), 'category': 'vehicle', 'priority': 'medium'},
            'truck': {'color': (255, 100, 0), 'category': 'vehicle', 'priority': 'medium'},
            'bus': {'color': (255, 150, 0), 'category': 'vehicle', 'priority': 'medium'},
            'motorcycle': {'color': (255, 200, 0), 'category': 'vehicle', 'priority': 'medium'},
            'bicycle': {'color': (255, 250, 0), 'category': 'vehicle', 'priority': 'low'},
            
            # Bagages et objets
            'bag': {'color': (0, 255, 0), 'category': 'object', 'priority': 'medium'},
            'backpack': {'color': (0, 255, 100), 'category': 'object', 'priority': 'medium'},
            'handbag': {'color': (0, 255, 150), 'category': 'object', 'priority': 'medium'},
            'suitcase': {'color': (0, 255, 200), 'category': 'object', 'priority': 'medium'},
            'umbrella': {'color': (0, 255, 250), 'category': 'object', 'priority': 'low'},
            
            # Électronique
            'laptop': {'color': (100, 0, 255), 'category': 'electronics', 'priority': 'medium'},
            'cell phone': {'color': (150, 0, 255), 'category': 'electronics', 'priority': 'low'},
            'keyboard': {'color': (200, 0, 255), 'category': 'electronics', 'priority': 'low'},
            'mouse': {'color': (250, 0, 255), 'category': 'electronics', 'priority': 'low'},
            
            # Animaux
            'dog': {'color': (128, 128, 128), 'category': 'animal', 'priority': 'low'},
            'cat': {'color': (150, 150, 150), 'category': 'animal', 'priority': 'low'},
            'bird': {'color': (180, 180, 180), 'category': 'animal', 'priority': 'low'},
            
            # Autres objets pertinents
            'bottle': {'color': (0, 200, 255), 'category': 'object', 'priority': 'low'},
            'cup': {'color': (0, 150, 255), 'category': 'object', 'priority': 'low'},
            'book': {'color': (0, 100, 255), 'category': 'object', 'priority': 'low'},
            'chair': {'color': (100, 100, 100), 'category': 'furniture', 'priority': 'low'},
            'couch': {'color': (120, 120, 120), 'category': 'furniture', 'priority': 'low'},
        }
        
        # Catégories de couleurs
        self.category_colors = {
            'person': (0, 0, 255),      # Rouge
            'vehicle': (255, 0, 0),     # Bleu
            'object': (0, 255, 0),       # Vert
            'electronics': (100, 0, 255), # Violet
            'animal': (128, 128, 128),   # Gris
            'furniture': (100, 100, 100) # Gris foncé
        }
    
    def _load_model(self):
        """Charge le modèle YOLO"""
        if not YOLO_AVAILABLE:
            logger.warning("YOLO non disponible")
            return
        
        try:
            import os
            from pathlib import Path
            
            # Chercher le modèle
            model_paths = [
                'yolov8n.pt',
                os.path.join(os.path.dirname(os.path.dirname(__file__)), 'yolov8n.pt'),
                str(Path(__file__).parent.parent / 'yolov8n.pt'),
            ]
            
            model_path = None
            for path in model_paths:
                if os.path.exists(path):
                    model_path = path
                    break
            
            if not model_path:
                model_path = 'yolov8n.pt'  # YOLO le téléchargera
            
            self.model = YOLO(model_path)
            logger.info(f"Modèle YOLO amélioré chargé: {model_path}")
            
        except Exception as e:
            logger.error(f"Erreur chargement modèle YOLO: {e}")
            self.model = None
    
    def detect_multiple_objects(self, 
                                frame: np.ndarray,
                                min_confidence: float = 0.4,
                                filter_non_security: bool = True) -> List[Dict]:
        """
        Détecte plusieurs objets avec couleurs différentes par type
        
        Args:
            frame: Image numpy array (BGR)
            min_confidence: Seuil de confiance minimum
            filter_non_security: Filtrer les objets non sécuritaires
            
        Returns:
            Liste de détections avec couleurs et catégories
        """
        if not self.model:
            logger.warning("Modèle YOLO non disponible")
            return []
        
        try:
            # Exécuter la détection
            results = self.model(frame, conf=min_confidence, verbose=False)
            
            detections = []
            
            for result in results:
                boxes = result.boxes
                if boxes is None or len(boxes) == 0:
                    continue
                
                for box in boxes:
                    cls = int(box.cls[0])
                    confidence = float(box.conf[0])
                    class_name = self.model.names[cls]
                    
                    # Filtrer les objets non sécuritaires si demandé
                    if filter_non_security and class_name not in self.security_classes:
                        continue
                    
                    # Extraire les coordonnées
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    
                    # Obtenir les informations de couleur et catégorie
                    class_info = self.security_classes.get(class_name, {
                        'color': (255, 255, 255),  # Blanc par défaut
                        'category': 'other',
                        'priority': 'low'
                    })
                    
                    detection = {
                        'type': class_name,
                        'class_name': class_name,
                        'confidence': confidence,
                        'bbox': {
                            'x': float(x1),
                            'y': float(y1),
                            'width': float(x2 - x1),
                            'height': float(y2 - y1)
                        },
                        'color': class_info['color'],
                        'category': class_info['category'],
                        'priority': class_info['priority'],
                        'timestamp': timezone.now().isoformat()
                    }
                    
                    detections.append(detection)
            
            logger.info(f"YOLO amélioré: {len(detections)} détections")
            return detections
            
        except Exception as e:
            logger.error(f"Erreur détection YOLO améliorée: {e}")
            return []
    
    def draw_detections(self, 
                       frame: np.ndarray, 
                       detections: List[Dict],
                       show_labels: bool = True,
                       show_confidence: bool = True) -> np.ndarray:
        """
        Dessine les détections sur l'image avec couleurs différentes
        
        Args:
            frame: Image numpy array (BGR)
            detections: Liste de détections
            show_labels: Afficher les labels
            show_confidence: Afficher la confiance
            
        Returns:
            Image avec détections dessinées
        """
        try:
            annotated_frame = frame.copy()
            
            for det in detections:
                bbox = det['bbox']
                x = int(bbox['x'])
                y = int(bbox['y'])
                w = int(bbox['width'])
                h = int(bbox['height'])
                
                # Couleur de la détection
                color = det.get('color', (255, 255, 255))
                color_bgr = (int(color[2]), int(color[1]), int(color[0]))  # RGB -> BGR
                
                # Dessiner le rectangle
                thickness = 3 if det.get('priority') == 'high' else 2
                cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color_bgr, thickness)
                
                # Dessiner le label
                if show_labels:
                    label_parts = [det['type']]
                    if show_confidence:
                        label_parts.append(f"{det['confidence']:.1%}")
                    
                    label = " ".join(label_parts)
                    
                    # Taille du texte
                    font = cv2.FONT_HERSHEY_SIMPLEX
                    font_scale = 0.6
                    font_thickness = 2
                    
                    # Calculer la taille du texte
                    (text_width, text_height), baseline = cv2.getTextSize(
                        label, font, font_scale, font_thickness
                    )
                    
                    # Rectangle de fond pour le texte
                    cv2.rectangle(
                        annotated_frame,
                        (x, y - text_height - baseline - 5),
                        (x + text_width, y),
                        color_bgr,
                        -1
                    )
                    
                    # Texte
                    cv2.putText(
                        annotated_frame,
                        label,
                        (x, y - baseline - 2),
                        font,
                        font_scale,
                        (255, 255, 255),  # Texte blanc
                        font_thickness
                    )
            
            return annotated_frame
            
        except Exception as e:
            logger.error(f"Erreur dessin détections: {e}")
            return frame
    
    def analyze_frame(self, 
                     image_data: bytes,
                     camera_id: int,
                     min_confidence: float = 0.4) -> Dict:
        """
        Analyse une frame complète avec détection multiple
        
        Args:
            image_data: Données de l'image (bytes)
            camera_id: ID de la caméra
            min_confidence: Seuil de confiance
            
        Returns:
            Résultat avec détections et image annotée
        """
        try:
            # Convertir bytes en numpy array
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                logger.error("Impossible de décoder l'image")
                return {"error": "Impossible de décoder l'image", "detections": []}
            
            # Détecter les objets
            detections = self.detect_multiple_objects(frame, min_confidence)
            
            # Dessiner les détections
            annotated_frame = self.draw_detections(frame, detections)
            
            # Encoder l'image annotée en base64
            _, buffer = cv2.imencode('.jpg', annotated_frame)
            annotated_base64 = base64.b64encode(buffer).decode('utf-8')
            
            return {
                "detections": detections,
                "detections_count": len(detections),
                "annotated_image": annotated_base64,
                "camera_id": camera_id,
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur analyse frame: {e}")
            return {
                "error": str(e),
                "detections": []
            }
    
    def get_detection_summary(self, detections: List[Dict]) -> Dict:
        """Résume les détections par catégorie"""
        summary = {
            'total': len(detections),
            'by_category': {},
            'by_priority': {'high': 0, 'medium': 0, 'low': 0},
            'by_type': {}
        }
        
        for det in detections:
            category = det.get('category', 'other')
            priority = det.get('priority', 'low')
            det_type = det.get('type', 'unknown')
            
            # Compter par catégorie
            summary['by_category'][category] = summary['by_category'].get(category, 0) + 1
            
            # Compter par priorité
            summary['by_priority'][priority] = summary['by_priority'].get(priority, 0) + 1
            
            # Compter par type
            summary['by_type'][det_type] = summary['by_type'].get(det_type, 0) + 1
        
        return summary


# Instance globale
enhanced_yolo = EnhancedYOLO()

