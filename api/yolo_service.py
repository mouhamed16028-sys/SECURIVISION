"""
Service YOLO pour la détection d'objets en temps réel.
"""
import logging
import numpy as np  # Import global - utilisé partout dans le fichier
from PIL import Image
import io
import base64
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Count, Q
from .models import Camera, AIDetection, Incident, Alert

logger = logging.getLogger(__name__)

# Classes YOLO pertinentes pour la sécurité
SECURITY_CLASSES = {
    'person': 'personne',
    'car': 'voiture',
    'truck': 'camion',
    'bus': 'bus',
    'motorcycle': 'moto',
    'bicycle': 'vélo',
    'dog': 'chien',
    'cat': 'chat',
    'bag': 'sac',
    'backpack': 'sac à dos',
    'handbag': 'sac à main',
    'suitcase': 'valise',
}

# Seuils de confiance par type
CONFIDENCE_THRESHOLDS = {
    'person': 0.5,
    'car': 0.6,
    'truck': 0.6,
    'bus': 0.6,
    'motorcycle': 0.5,
    'bicycle': 0.5,
    'dog': 0.5,
    'cat': 0.5,
    'bag': 0.4,
    'backpack': 0.4,
    'handbag': 0.4,
    'suitcase': 0.4,
    'other': 0.5,
}

# Types nécessitant une alerte immédiate (seulement les plus critiques)
CRITICAL_TYPES = ['person']  # Seulement les personnes pour les incidents

# Types de mouvement (moins critiques, ne créent pas d'incidents automatiquement)
MOVEMENT_TYPES = ['car', 'truck', 'bus', 'motorcycle']

# Seuils de confiance minimum pour créer un incident
INCIDENT_CONFIDENCE_THRESHOLDS = {
    'person': 0.75,  # Seuil élevé pour éviter les faux positifs
    'car': 0.85,     # Très élevé pour les voitures
    'truck': 0.85,
    'bus': 0.85,
}

# Seuil de taille minimum pour considérer une détection comme significative
MIN_DETECTION_SIZE = 0.05  # 5% de la taille de l'image minimum


class YOLOSecurity:
    """
    Service de détection YOLO pour la sécurité.
    CORRECTION : Ajout d'un cache pour partager les dernières détections avec l'interface graphique.
    """
    
    def __init__(self):
        self.model = None
        # CORRECTION : Cache des dernières détections pour accès externe
        self.last_detections = []  # Stocker les dernières détections
        self.last_frame = None  # Dernier frame analysé
        self.last_detections_timestamp = None  # Timestamp des dernières détections
        self.last_annotated_frame = None  # Dernier frame avec boxes dessinées
        import threading
        self._cache_lock = threading.Lock()  # Lock pour thread-safety
        # CORRECTION : Option pour désactiver la sauvegarde DB en cas de verrous fréquents
        self.save_to_db = True  # Par défaut, sauvegarder en DB
        self.db_lock_failures = 0  # Compteur d'échecs de verrouillage
        self._last_successful_save = None  # Timestamp de la dernière sauvegarde réussie
        self._load_model()
    
    def _load_model(self):
        """Charge le modèle YOLO."""
        try:
            from ultralytics import YOLO
            import os
            from pathlib import Path
            
            # Chercher le fichier modèle dans plusieurs emplacements
            model_paths = [
                'yolov8n.pt',  # Répertoire courant
                os.path.join(os.path.dirname(os.path.dirname(__file__)), 'yolov8n.pt'),  # Racine du projet
                str(Path(__file__).parent.parent / 'yolov8n.pt'),  # Alternative avec pathlib
            ]
            
            model_path = None
            for path in model_paths:
                if os.path.exists(path):
                    model_path = path
                    break
            
            if not model_path:
                # Si le fichier n'existe pas, YOLO le téléchargera automatiquement
                logger.info("Fichier yolov8n.pt non trouvé, YOLO va le télécharger automatiquement")
                model_path = 'yolov8n.pt'
            
            # Utiliser yolov8n (nano) pour la performance en temps réel
            self.model = YOLO(model_path)
            logger.info(f"Modèle YOLO chargé avec succès depuis: {model_path}")
        except ImportError:
            logger.warning("Ultralytics YOLO non installé. Installation: pip install ultralytics")
            self.model = None
        except Exception as e:
            logger.error(f"Erreur lors du chargement du modèle YOLO: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.model = None
    
    def is_available(self) -> bool:
        """Vérifie si le modèle YOLO est disponible."""
        return self.model is not None
    
    def analyze_frame(self, image_data: bytes, camera_id: int, 
                     min_confidence: float = 0.5) -> List[Dict]:
        """
        Analyse une image et retourne les détections.
        
        Args:
            image_data: Données de l'image (bytes)
            camera_id: ID de la caméra
            min_confidence: Seuil de confiance minimum
            
        Returns:
            Liste des détections avec bbox, type, confidence
        """
        logger.info(f"🔍 Analyse YOLO: caméra {camera_id}, taille image: {len(image_data)} bytes, save_to_db={self.save_to_db}")
        
        if not self.is_available():
            logger.error("❌ Service YOLO non disponible - modèle non chargé")
            return []
        
        try:
            # Convertir les bytes en image PIL
            image = Image.open(io.BytesIO(image_data))
            # CORRECTION : Utiliser numpy directement depuis le module importé en haut
            import numpy
            image_array = numpy.array(image)
            
            # Exécuter la détection YOLO
            logger.info(f"🔍 Exécution YOLO sur image {image_array.shape}, confiance min: {min_confidence}")
            results = self.model(image_array, conf=min_confidence, verbose=False)
            logger.info(f"✅ YOLO a retourné {len(results)} résultat(s)")
            
            # Vérifier si le modèle a vraiment analysé
            if results is None:
                logger.warning("⚠️ YOLO a retourné None - problème avec le modèle")
                return []
            
            detections = []
            # CORRECTION : Récupérer la caméra avec retry pour éviter "database is locked"
            camera = None
            max_retries = 3
            retry_delay = 0.1
            
            for attempt in range(max_retries):
                try:
                    camera = Camera.objects.get(id=camera_id)
                    break  # Succès
                except Exception as db_error:
                    error_msg = str(db_error).lower()
                    if 'locked' in error_msg and attempt < max_retries - 1:
                        wait_time = retry_delay * (attempt + 1)
                        logger.warning(f"⚠️ Base de données verrouillée lors récupération caméra (tentative {attempt + 1}/{max_retries}), attente {wait_time:.2f}s...")
                        import time
                        time.sleep(wait_time)
                        continue
                    else:
                        logger.error(f"❌ Erreur récupération caméra (tentative {attempt + 1}/{max_retries}): {db_error}")
                        if attempt == max_retries - 1:
                            logger.error(f"❌ Impossible de récupérer la caméra {camera_id} après {max_retries} tentatives")
                            return []
            
            if camera is None:
                logger.error(f"❌ Caméra {camera_id} non trouvée ou inaccessible")
                return []
            
            # Vérifier si on a des résultats
            if not results or len(results) == 0:
                logger.warning("⚠️ Aucun résultat YOLO - aucune détection trouvée dans l'image")
                # CORRECTION : Mettre à jour le cache même si aucune détection (pour éviter de retourner d'anciennes détections)
                with self._cache_lock:
                    self.last_detections = []
                    self.last_frame = numpy.array(image_array).copy()  # Utiliser numpy directement
                    self.last_detections_timestamp = timezone.now()
                return []
            
            # CORRECTION : Convertir l'image en BGR AVANT la boucle pour qu'elle soit toujours disponible
            import cv2
            frame_bgr = cv2.cvtColor(image_array, cv2.COLOR_RGB2BGR)
            
            total_boxes_found = 0
            for result in results:
                boxes = result.boxes
                if boxes is None or len(boxes) == 0:
                    logger.debug("Aucune boîte de détection dans ce résultat")
                    continue
                
                total_boxes_found += len(boxes)
                logger.info(f"📦 Traitement de {len(boxes)} boîte(s) de détection (total: {total_boxes_found})")
                for box in boxes:
                    # Extraire les informations
                    cls = int(box.cls[0])
                    confidence = float(box.conf[0])
                    class_name = self.model.names[cls]
                    
                    # Filtrer uniquement les classes de sécurité
                    if class_name not in SECURITY_CLASSES:
                        continue
                    
                    # Vérifier le seuil spécifique à la classe
                    threshold = CONFIDENCE_THRESHOLDS.get(class_name, min_confidence)
                    if confidence < threshold:
                        continue
                    
                    # Extraire les coordonnées de la bounding box
                    # YOLO retourne les coordonnées en pixels absolus
                    # CORRECTION : Utiliser numpy directement pour éviter les problèmes de scope
                    x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                    bbox_x = float(x1)
                    bbox_y = float(y1)
                    bbox_width = float(x2 - x1)
                    bbox_height = float(y2 - y1)
                    
                    logger.info(f"Bbox brute: x1={bbox_x:.1f}, y1={bbox_y:.1f}, w={bbox_width:.1f}, h={bbox_height:.1f}")
                    
                    # Utiliser le temps simulé si disponible pour la détection
                    from .time_simulator import time_simulator
                    current_time_for_detection = time_simulator.get_current_time()
                    
                    # CORRECTION : Créer la détection avec retry pour éviter "database is locked"
                    detection = None
                    
                    # CORRECTION : Réactiver automatiquement la sauvegarde DB après 30 secondes
                    # (pour éviter une désactivation permanente)
                    if not self.save_to_db and self._last_successful_save is not None:
                        import time
                        time_since_last_success = time.time() - self._last_successful_save
                        if time_since_last_success > 30:  # 30 secondes
                            logger.info(f"🔄 Réactivation automatique de la sauvegarde DB après {time_since_last_success:.1f}s")
                            self.save_to_db = True
                            self.db_lock_failures = 0
                    
                    # Si sauvegarde DB désactivée (trop d'échecs), passer directement à la détection virtuelle
                    if not self.save_to_db:
                        logger.debug("💾 Sauvegarde DB désactivée (trop d'échecs précédents), détection virtuelle uniquement")
                        detection = None
                    else:
                        max_retries = 3
                        retry_delay = 0.1
                        
                        for attempt in range(max_retries):
                            try:
                                detection = AIDetection.objects.create(
                                    camera=camera,
                                    detection_type=class_name if class_name in SECURITY_CLASSES else 'other',
                                    confidence=confidence,
                                    bbox_x=bbox_x,
                                    bbox_y=bbox_y,
                                    bbox_width=bbox_width,
                                    bbox_height=bbox_height,
                                    timestamp=current_time_for_detection  # Utiliser le temps simulé si actif
                                )
                                # Réinitialiser le compteur d'échecs en cas de succès
                                self.db_lock_failures = 0
                                import time
                                self._last_successful_save = time.time()
                                # CORRECTION : Réactiver la sauvegarde DB si elle avait été désactivée
                                if not self.save_to_db:
                                    self.save_to_db = True
                                    logger.info("✅ Sauvegarde DB réactivée après succès")
                                break  # Succès, sortir de la boucle
                            except Exception as db_error:
                                error_msg = str(db_error).lower()
                                if 'locked' in error_msg:
                                    self.db_lock_failures += 1
                                    # Si trop d'échecs consécutifs, désactiver temporairement la sauvegarde DB
                                    if self.db_lock_failures >= 5:
                                        logger.warning(f"⚠️ Trop d'échecs DB ({self.db_lock_failures}), désactivation temporaire de la sauvegarde DB")
                                        self.save_to_db = False
                                        detection = None
                                        break
                                    
                                    if attempt < max_retries - 1:
                                        wait_time = retry_delay * (attempt + 1)  # Backoff exponentiel
                                        logger.warning(f"⚠️ Base de données verrouillée (tentative {attempt + 1}/{max_retries}), attente {wait_time:.2f}s...")
                                        import time
                                        time.sleep(wait_time)
                                        continue
                                    else:
                                        logger.warning(f"⚠️ Impossible de sauvegarder en DB après {max_retries} tentatives")
                                        detection = None
                                        break
                                else:
                                    # Autre erreur DB
                                    logger.error(f"❌ Erreur création AIDetection (tentative {attempt + 1}/{max_retries}): {db_error}")
                                    if attempt == max_retries - 1:
                                        detection = None
                                        break
                    
                    # Si la création en DB a échoué, créer une détection virtuelle
                    if detection is None:
                        detection_id = None
                        detection_timestamp = current_time_for_detection
                    else:
                        detection_id = detection.id
                        detection_timestamp = detection.timestamp
                    
                    detections.append({
                        'id': detection_id,
                        'type': class_name,
                        'type_fr': SECURITY_CLASSES.get(class_name, class_name),
                        'confidence': confidence,
                        'bbox': {
                            'x': bbox_x,
                            'y': bbox_y,
                            'width': bbox_width,
                            'height': bbox_height
                        },
                        'timestamp': detection_timestamp.isoformat() if hasattr(detection_timestamp, 'isoformat') else str(detection_timestamp),
                        'saved_to_db': detection is not None
                    })
                    if detection:
                        logger.info(f"Détection ajoutée: {class_name} ({confidence:.2%}) - ID: {detection_id}")
                    else:
                        logger.info(f"Détection virtuelle: {class_name} ({confidence:.2%}) - Non sauvegardée en DB")
                    
                    # Utiliser le temps simulé si disponible, sinon le temps réel
                    from .time_simulator import time_simulator
                    # IMPORTANT: Pour les tests, on doit utiliser le temps simulé
                    # CORRECTION : Utiliser detection_timestamp au lieu de detection.timestamp (peut être None)
                    if time_simulator.simulation_time is not None:
                        analysis_timestamp = time_simulator.simulation_time
                        logger.info(f"⏰ Utilisation temps simulé pour analyse: {analysis_timestamp.strftime('%H:%M:%S')} (heure: {analysis_timestamp.hour}h)")
                    else:
                        # Utiliser detection_timestamp (qui est toujours défini, même si detection is None)
                        analysis_timestamp = detection_timestamp
                        logger.info(f"⏰ Utilisation temps réel pour analyse: {analysis_timestamp.strftime('%H:%M:%S')} (heure: {analysis_timestamp.hour}h)")
                    
                    detection_dict = {
                        'type': class_name,
                        'confidence': confidence,
                        'bbox': {
                            'x': bbox_x,
                            'y': bbox_y,
                            'width': bbox_width,
                            'height': bbox_height
                        },
                        'timestamp': analysis_timestamp
                    }
                    
                    # Vérifier la zone de la caméra
                    is_private_zone = False
                    if camera:
                        try:
                            if hasattr(camera, 'is_private_zone'):
                                is_private_zone = camera.is_private_zone()
                            elif hasattr(camera, 'location'):
                                location_lower = (camera.location or '').lower()
                                is_private_zone = 'priv' in location_lower
                        except Exception as e:
                            logger.warning(f"Erreur vérification zone: {e}")
                    
                    # Utiliser le nouveau moteur d'intelligence pour toutes les zones
                    # Il gère correctement les zones privées ET principales
                    from backend.intelligence_engine import security_intelligence_engine
                    
                    if is_private_zone:
                        logger.info(f"🔒 Zone privée détectée - Traitement avec backend.intelligence_engine")
                    else:
                        logger.info(f"🔍 Zone principale détectée - Traitement avec backend.intelligence_engine")
                    
                    intelligent_incident = security_intelligence_engine.process_detection(
                        yolo_detection=detection_dict,
                        camera=camera,
                        timestamp=analysis_timestamp,
                        yolo_frame=frame_bgr
                    )
                    
                    if intelligent_incident:
                        incident_id = intelligent_incident.get('id', 'N/A')
                        incident_type = intelligent_incident.get('incident_type', 'N/A')
                        logger.info(f"✅ Incident #{incident_id} créé ({incident_type})")
                    else:
                        logger.debug(f"ℹ️ Aucun incident créé (accès autorisé ou confiance insuffisante)")
                    
                    # NOTE : Le code ci-dessous qui utilisait intelligent_incident est maintenant désactivé
                    # car le traitement est asynchrone. Les incidents sont créés par process_detection en arrière-plan.
                    # CORRECTION : Créer l'incident même si la détection n'a pas été sauvegardée en DB
                    # (le moteur d'intelligence peut créer des incidents avec des détections virtuelles)
                    if False:  # Désactivé car traitement asynchrone
                        # Créer l'incident intelligent avec capture séquentielle
                        # Note: Le moteur d'intelligence gère déjà la création d'incidents, donc cette méthode
                        # pourrait être redondante. On la garde pour compatibilité mais on ne bloque plus sur detection is not None
                        try:
                            # Si detection est None, créer une détection virtuelle pour _create_intelligent_incident_with_capture
                            virtual_detection = detection
                            if virtual_detection is None:
                                # Créer un objet virtuel avec les attributs nécessaires
                                class VirtualDetection:
                                    def __init__(self, class_name, confidence, bbox_x, bbox_y, bbox_width, bbox_height, timestamp):
                                        self.detection_type = class_name
                                        self.confidence = confidence
                                        self.bbox_x = bbox_x
                                        self.bbox_y = bbox_y
                                        self.bbox_width = bbox_width
                                        self.bbox_height = bbox_height
                                        self.timestamp = timestamp
                                
                                virtual_detection = VirtualDetection(
                                    class_name, confidence, bbox_x, bbox_y, bbox_width, bbox_height, detection_timestamp
                                )
                            
                            self._create_intelligent_incident_with_capture(
                                camera, intelligent_incident, virtual_detection, image_array
                            )
                        except Exception as incident_error:
                            logger.error(f"❌ Erreur création incident intelligent: {incident_error}")
                            import traceback
                            logger.debug(traceback.format_exc())
            
            # CORRECTION : Sauvegarder les détections dans le cache pour accès externe
            with self._cache_lock:
                self.last_detections = detections.copy()
                self.last_frame = image_array.copy()
                self.last_detections_timestamp = timezone.now()
                # Créer le frame annoté avec les boxes
                self.last_annotated_frame = self._draw_boxes_on_frame(frame_bgr, detections)
            
            logger.info(f"Total détections: {len(detections)}")
            
            return detections
            
        except Exception as e:
            error_msg = str(e).lower()
            if 'locked' in error_msg:
                logger.warning(f"⚠️ Base de données verrouillée lors de l'analyse YOLO: {e}")
                logger.warning("⚠️ Retour des détections en cache si disponibles...")
                # Essayer de retourner les détections en cache en cas d'erreur DB
                try:
                    cached_detections = self.get_last_detections(max_age_seconds=5.0)
                    if cached_detections:
                        logger.info(f"✅ Retour de {len(cached_detections)} détection(s) depuis le cache")
                        return cached_detections
                except:
                    pass
            else:
                logger.error(f"Erreur lors de l'analyse YOLO: {e}")
                import traceback
                logger.error(traceback.format_exc())
            return []
    
    def _should_create_incident(self, camera: Camera, detection_type: str, 
                                confidence: float, detection: AIDetection, 
                                image_shape: Tuple[int, int]) -> bool:
        """
        Détermine si une détection doit créer un incident.
        Critères stricts pour éviter les faux positifs.
        """
        try:
            # 1. Vérifier le type - seulement les types vraiment critiques
            if detection_type not in CRITICAL_TYPES:
                return False
            
            # 2. Vérifier le seuil de confiance minimum pour ce type
            min_confidence = INCIDENT_CONFIDENCE_THRESHOLDS.get(detection_type, 0.8)
            if confidence < min_confidence:
                logger.debug(f"Confiance trop faible pour incident: {confidence:.2%} < {min_confidence:.2%}")
                return False
            
            # 3. Vérifier la taille de la détection (éviter les petits objets lointains)
            image_height, image_width = image_shape
            detection_area = (detection.bbox_width * detection.bbox_height)
            image_area = float(image_width * image_height)
            relative_size = detection_area / image_area if image_area > 0 else 0
            
            if relative_size < MIN_DETECTION_SIZE:
                logger.debug(f"Détection trop petite pour incident: {relative_size:.2%} < {MIN_DETECTION_SIZE:.2%}")
                return False
            
            # 4. Vérifier s'il y a déjà un incident récent du même type (éviter les doublons)
            recent_threshold = timezone.now() - timedelta(minutes=2)  # 2 minutes au lieu de 30 secondes
            recent_incident = Incident.objects.filter(
                camera=camera,
                incident_type='intrusion' if detection_type == 'person' else 'motion',
                timestamp__gte=recent_threshold,
                is_resolved=False
            ).first()
            
            if recent_incident:
                logger.debug(f"Incident récent déjà existant pour cette caméra (évite doublon)")
                return False
            
            # 5. Vérifier le nombre d'incidents récents (éviter le spam)
            last_hour = timezone.now() - timedelta(hours=1)
            recent_count = Incident.objects.filter(
                camera=camera,
                timestamp__gte=last_hour,
                is_resolved=False
            ).count()
            
            if recent_count >= 10:  # Maximum 10 incidents par heure par caméra
                logger.warning(f"Trop d'incidents récents pour {camera.name} ({recent_count}), incident ignoré")
                return False
            
            # 6. Vérifier la position (éviter les détections en bordure qui sont souvent des faux positifs)
            border_threshold = 0.1  # 10% des bords
            bbox_x = detection.bbox_x
            bbox_y = detection.bbox_y
            bbox_width = detection.bbox_width
            bbox_height = detection.bbox_height
            
            is_near_border = (
                bbox_x < image_width * border_threshold or 
                bbox_x + bbox_width > image_width * (1 - border_threshold) or
                bbox_y < image_height * border_threshold or
                bbox_y + bbox_height > image_height * (1 - border_threshold)
            )
            
            if is_near_border:
                # Détection en bordure - nécessite une confiance très élevée
                if confidence < 0.9:
                    logger.debug(f"Détection en bordure avec confiance modérée ({confidence:.2%}), ignorée")
                    return False
            
            # Tous les critères sont remplis
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors de l'évaluation de création d'incident: {e}")
            return False
    
    def _create_intelligent_incident_with_capture(self, camera: Camera, 
                                                   intelligent_incident: Dict,
                                                   detection: AIDetection,
                                                   initial_frame: np.ndarray):
        """Crée un incident intelligent avec capture séquentielle."""
        try:
            # Créer l'incident avec les données du moteur d'intelligence
            incident = Incident.objects.create(
                camera=camera,
                incident_type=intelligent_incident['incident_type'],
                description=intelligent_incident['description'],
                timestamp=intelligent_incident['timestamp']
            )
            
            # Créer une alerte avec niveau basé sur la sévérité
            severity = intelligent_incident.get('severity', 'medium')
            alert_level_map = {
                'HIGH': 'high',
                'MEDIUM': 'medium',
                'LOW': 'low',
                'CRITICAL': 'critical'
            }
            alert_level = alert_level_map.get(severity, 'medium')
            
            Alert.objects.create(
                incident=incident,
                alert_level=alert_level,
                message=(
                    f"[INTELLIGENCE CONTEXTUELLE] {intelligent_incident['description']}\n"
                    f"Confiance: {intelligent_incident['confidence']:.1%}\n"
                    f"Sévérité: {severity}"
                )
            )
            
            # Sauvegarder l'analyse contextuelle dans HybridAnalysis
            try:
                from .models import HybridAnalysis
                HybridAnalysis.objects.create(
                    camera=camera,
                    yolo_detections=[{
                        'type': detection.detection_type,
                        'confidence': detection.confidence,
                        'bbox': {
                            'x': detection.bbox_x,
                            'y': detection.bbox_y,
                            'width': detection.bbox_width,
                            'height': detection.bbox_height
                        }
                    }],
                    context_analysis=intelligent_incident.get('context_data', {}),
                    risk_level=int(self._severity_to_risk_level(severity)),
                    is_real_incident=True,
                    timestamp=intelligent_incident['timestamp']
                )
            except Exception as e:
                logger.warning(f"Erreur sauvegarde HybridAnalysis: {e}")
            
            # Capturer la séquence de photos
            try:
                from .smart_capture import smart_capture
                capture_result = smart_capture.capture_incident_sequence(
                    camera_source=camera.ip_address,
                    incident=incident,
                    initial_frame=initial_frame
                )
                logger.info(f"✅ Séquence de {capture_result.get('photos_count', 0)} photos capturée pour incident {incident.id}")
            except Exception as e:
                logger.warning(f"Erreur capture séquentielle pour incident {incident.id}: {e}")
            
            logger.info(
                f"✅ Incident intelligent créé: {incident.id} - "
                f"{intelligent_incident['incident_type']} - "
                f"Sévérité: {severity} - "
                f"Raison: {intelligent_incident['description']}"
            )
            
            # Déclencher la notification email en arrière-plan
            try:
                import time
                time.sleep(0.5)  # Délai court pour permettre au processus principal de continuer
                from .email_notifier import trigger_email_notification
                trigger_email_notification(incident.id)
                logger.info(f"Notification email programmée pour incident {incident.id}")
            except Exception as e:
                logger.warning(f"Erreur programmation email: {str(e)}")
                # Ne pas bloquer si l'email échoue
            
        except Exception as e:
            logger.error(f"Erreur lors de la création d'incident intelligent: {e}")
    
    def _severity_to_risk_level(self, severity: str) -> int:
        """Convertit une sévérité en niveau de risque (0-10)"""
        mapping = {
            'CRITICAL': 10,
            'HIGH': 8,
            'MEDIUM': 5,
            'LOW': 2
        }
        return mapping.get(severity, 5)
    
    def get_detection_stats(self, camera_id: Optional[int] = None, 
                           hours: int = 24) -> Dict:
        """
        Récupère les statistiques des détections.
        
        Args:
            camera_id: ID de la caméra (None pour toutes)
            hours: Nombre d'heures à considérer
            
        Returns:
            Dictionnaire avec statistiques
        """
        try:
            since = timezone.now() - timedelta(hours=hours)
            query = AIDetection.objects.filter(timestamp__gte=since)
            
            if camera_id:
                query = query.filter(camera_id=camera_id)
            
            total = query.count()
            
            # Statistiques par type
            by_type = query.values('detection_type').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # Dernières détections
            recent = query.order_by('-timestamp')[:10]
            
            return {
                'total_detections': total,
                'by_type': [
                    {
                        'type': item['detection_type'],
                        'type_fr': SECURITY_CLASSES.get(item['detection_type'], item['detection_type']),
                        'count': item['count']
                    }
                    for item in by_type
                ],
                'recent_count': recent.count(),
                'period_hours': hours
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des stats: {e}")
            return {
                'total_detections': 0,
                'by_type': [],
                'recent_count': 0,
                'period_hours': hours
            }
    
    def get_recent_detections(self, camera_id: Optional[int] = None, 
                              limit: int = 20) -> List[Dict]:
        """Récupère les détections récentes."""
        try:
            query = AIDetection.objects.all().order_by('-timestamp')
            
            if camera_id:
                query = query.filter(camera_id=camera_id)
            
            detections = query[:limit]
            
            return [
                {
                    'id': d.id,
                    'camera_id': d.camera.id,
                    'camera_name': d.camera.name,
                    'type': d.detection_type,
                    'type_fr': SECURITY_CLASSES.get(d.detection_type, d.detection_type),
                    'confidence': d.confidence,
                    'bbox': {
                        'x': d.bbox_x,
                        'y': d.bbox_y,
                        'width': d.bbox_width,
                        'height': d.bbox_height
                    },
                    'timestamp': d.timestamp.isoformat()
                }
                for d in detections
            ]
            
        except Exception as e:
            logger.error(f"Erreur lors de la récupération des détections: {e}")
            return []
    
    def get_last_detections(self, max_age_seconds: float = 2.0) -> List[Dict]:
        """
        CORRECTION : Récupère les dernières détections de l'instance YOLO en cours.
        
        Args:
            max_age_seconds: Détections de moins de X secondes seulement (défaut: 2s)
            
        Returns:
            Liste des dernières détections ou liste vide si trop anciennes
        """
        with self._cache_lock:
            if not self.last_detections or self.last_detections_timestamp is None:
                return []
            
            # Vérifier l'âge des détections
            from datetime import timedelta
            age = (timezone.now() - self.last_detections_timestamp).total_seconds()
            
            if age > max_age_seconds:
                logger.debug(f"Détections trop anciennes ({age:.1f}s > {max_age_seconds}s)")
                return []
            
            logger.info(f"✅ Récupéré {len(self.last_detections)} détection(s) depuis cache YOLO (âge: {age:.1f}s)")
            return self.last_detections.copy()
    
    def get_last_frame_with_boxes(self) -> Optional[np.ndarray]:
        """
        CORRECTION : Récupère le dernier frame avec les bounding boxes dessinées.
        
        Returns:
            Frame numpy array (BGR) avec boxes dessinées ou None
        """
        with self._cache_lock:
            if self.last_annotated_frame is not None:
                return self.last_annotated_frame.copy()
            return None
    
    def _draw_boxes_on_frame(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        Dessine les boxes sur un frame (utilisé pour le cache).
        
        Args:
            frame: Frame numpy array (BGR)
            detections: Liste de détections
            
        Returns:
            Frame annoté
        """
        try:
            import cv2
            annotated = frame.copy()
            
            for det in detections:
                bbox = det.get('bbox', {})
                x = int(bbox.get('x', 0))
                y = int(bbox.get('y', 0))
                w = int(bbox.get('width', 0))
                h = int(bbox.get('height', 0))
                
                # Couleur rouge pour les personnes (comme les carrés rouges de l'interface)
                det_type = det.get('type', '').lower()
                if det_type == 'person':
                    color = (0, 0, 255)  # Rouge en BGR
                else:
                    color = (0, 255, 0)  # Vert pour les autres
                
                # Dessiner le rectangle
                cv2.rectangle(annotated, (x, y), (x + w, y + h), color, 2)
                
                # Label avec confiance
                label = f"{det.get('type', 'unknown')} {det.get('confidence', 0):.1%}"
                cv2.putText(annotated, label, (x, y - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            return annotated
            
        except Exception as e:
            logger.error(f"Erreur dessin boxes: {e}")
            return frame


# Instance globale du service YOLO
yolo_service = YOLOSecurity()

