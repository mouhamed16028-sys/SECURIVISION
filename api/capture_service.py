"""
Service de capture intelligent pour SECURIVISION
Capture séquentielle d'images lors d'incidents avec analyse YOLO
"""
import logging
import time
import base64
import cv2
import numpy as np
import threading
from typing import List, Dict, Optional, Any
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from django.db.models import Max

from .models import Incident, IncidentCapture, Camera

logger = logging.getLogger(__name__)


class USBCameraSingleton:
    """
    Singleton pour gérer une seule instance de caméra USB
    La caméra reste ouverte pendant toute la séquence de captures
    et se ferme automatiquement après 10 secondes d'inactivité
    """
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super(USBCameraSingleton, cls).__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._camera = None
        self._last_access_time = 0
        self._inactivity_timeout = 10.0  # 10 secondes d'inactivité
        self._lock = threading.Lock()
        self._device_index = 0
        logger.info("✅ USBCameraSingleton initialisé")
    
    def get_camera(self, device_index: int = 0) -> Optional[cv2.VideoCapture]:
        """
        Obtient ou crée l'instance de caméra USB
        La caméra reste ouverte et se ferme automatiquement après inactivité
        
        Args:
            device_index: Index de la caméra (défaut: 0)
            
        Returns:
            Instance cv2.VideoCapture ou None si erreur
        """
        with self._lock:
            current_time = time.time()
            
            # Si la caméra existe et est ouverte, vérifier l'inactivité
            if self._camera is not None and self._camera.isOpened():
                # Vérifier si la caméra a expiré (inactivité)
                if current_time - self._last_access_time > self._inactivity_timeout:
                    logger.info(f"🔓 Caméra inactive depuis {self._inactivity_timeout}s, fermeture automatique")
                    try:
                        self._camera.release()
                    except:
                        pass
                    self._camera = None
                else:
                    # Caméra toujours active, mettre à jour le timestamp
                    self._last_access_time = current_time
                    logger.info(f"✅ Réutilisation caméra USB (device_index={device_index})")
                    return self._camera
            
            # Ouvrir une nouvelle caméra
            if self._camera is None or not self._camera.isOpened():
                logger.info(f"🔧 Ouverture caméra USB (device_index={device_index}) - backend AUTO")
                try:
                    self._camera = cv2.VideoCapture(device_index)
                    
                    if not self._camera.isOpened():
                        logger.error(f"❌ Impossible d'ouvrir la caméra USB (device_index={device_index})")
                        return None
                    
                    # Configurer la caméra
                    try:
                        self._camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                        self._camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                        self._camera.set(cv2.CAP_PROP_FPS, 10)
                        self._camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    except Exception as config_error:
                        logger.warning(f"⚠️ Erreur configuration caméra: {config_error}")
                    
                    # Attendre que la caméra soit prête
                    time.sleep(0.2)
                    
                    # Vider le buffer
                    for _ in range(3):
                        try:
                            self._camera.grab()
                        except:
                            break
                    
                    self._device_index = device_index
                    self._last_access_time = current_time
                    logger.info(f"✅ Caméra USB ouverte et configurée (device_index={device_index})")
                    
                except Exception as e:
                    logger.error(f"❌ Erreur ouverture caméra USB: {e}")
                    self._camera = None
                    return None
            
            return self._camera
    
    def read_frame(self, device_index: int = 0) -> Optional[np.ndarray]:
        """
        Lit un frame depuis la caméra USB
        
        Args:
            device_index: Index de la caméra (défaut: 0)
            
        Returns:
            Frame numpy array ou None si erreur
        """
        with self._lock:
            camera = self.get_camera(device_index)
            if camera is None:
                return None
            
            try:
                # Utiliser grab() + retrieve() pour une capture plus fiable
                if camera.grab():
                    ret, frame = camera.retrieve()
                    if ret and frame is not None and frame.size > 0:
                        self._last_access_time = time.time()
                        return frame
                    else:
                        logger.warning("⚠️ Impossible de récupérer le frame après grab()")
                else:
                    logger.warning("⚠️ Impossible de grab() le frame")
            except Exception as e:
                logger.error(f"❌ Erreur lecture frame: {e}")
            
            return None
    
    def release(self):
        """
        Force la libération de la caméra
        """
        with self._lock:
            if self._camera is not None:
                try:
                    self._camera.release()
                    logger.info("🔓 Caméra USB libérée manuellement")
                except:
                    pass
                self._camera = None
                self._last_access_time = 0


# Instance globale du singleton
usb_camera_singleton = USBCameraSingleton()

# Import YOLO
try:
    from ultralytics import YOLO
    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    YOLO = None
    logger.warning("Ultralytics YOLO non disponible pour les captures")


class IntelligentCaptureService:
    """
    Service intelligent de capture séquentielle pour incidents
    Capture 5 images avec analyse YOLO et superposition des détections
    """
    
    def __init__(self):
        """Initialise le service de capture"""
        self.yolo_model = None
        if YOLO_AVAILABLE:
            try:
                self.yolo_model = YOLO('yolov8n.pt')
                logger.info("Modèle YOLO chargé pour les captures")
            except Exception as e:
                logger.warning(f"Impossible de charger YOLO: {e}")
        
        # Couleurs pour les types d'objets
        self.color_map = {
            'person': (0, 0, 255),      # Rouge
            'car': (0, 255, 0),         # Vert
            'truck': (255, 0, 0),       # Bleu
            'bus': (255, 255, 0),       # Cyan
            'motorcycle': (255, 0, 255), # Magenta
            'bicycle': (0, 255, 255),   # Jaune
            'backpack': (128, 0, 128),  # Violet
            'handbag': (255, 165, 0),   # Orange
            'suitcase': (0, 128, 255),  # Bleu clair
            'laptop': (255, 192, 203),  # Rose
            'cell phone': (144, 238, 144), # Vert clair
            'default': (255, 255, 255)  # Blanc
        }
    
    def capture_incident_sequence(self, 
                                  incident_id: int, 
                                  video_source: Any = None,
                                  num_captures: int = 5,  # 5 captures comme demandé
                                  interval_seconds: float = 0.1) -> List[IncidentCapture]:  # CORRECTION : 0,1s entre captures pour accélérer
        """
        Capture une séquence d'images lors d'un incident
        Utilise le singleton USB pour éviter les blocages
        
        Args:
            incident_id: ID de l'incident
            video_source: Source vidéo (cv2.VideoCapture, URL, frame numpy, ou None pour USB)
            num_captures: Nombre de captures (défaut: 5)
            interval_seconds: Intervalle entre captures en secondes (défaut: 0.5)
            
        Returns:
            Liste des captures créées
        """
        try:
            # Récupérer l'incident
            incident = Incident.objects.get(id=incident_id)
            camera = incident.camera
            
            logger.info(f"📸 Démarrage capture séquence pour incident {incident_id} ({num_captures} captures)")
            
            # Vérifier les captures existantes pour déterminer le prochain numéro de séquence
            existing_captures = IncidentCapture.objects.filter(incident_id=incident_id)
            max_sequence = existing_captures.aggregate(Max('sequence_number'))['sequence_number__max'] or 0
            start_sequence = max_sequence + 1
            logger.info(f"📸 Captures existantes: {existing_captures.count()}, prochain numéro: {start_sequence}")
            
            captures = []
            frames = []
            
            # Gérer différents types de sources vidéo
            if isinstance(video_source, np.ndarray):
                # Frame numpy directement (utiliser le frame YOLO si fourni)
                logger.info("📸 Utilisation du frame YOLO fourni")
                frames = [video_source] * num_captures
            elif video_source is None or (isinstance(video_source, str) and video_source.isdigit()):
                # Utiliser le singleton USB pour les caméras USB
                device_index = int(video_source) if isinstance(video_source, str) and video_source.isdigit() else 0
                logger.info(f"📸 Utilisation du singleton USB (device_index={device_index})")
                
                # Capturer 5 frames avec le singleton (caméra reste ouverte)
                for i in range(num_captures):
                    frame = usb_camera_singleton.read_frame(device_index)
                    if frame is not None:
                        frames.append(frame)
                        logger.info(f"✅ Frame {i+1}/{num_captures} capturé")
                    else:
                        logger.warning(f"⚠️ Frame {i+1}/{num_captures} non capturé")
                        # Utiliser le dernier frame valide ou créer un frame vide
                        if frames:
                            frames.append(frames[-1].copy())
                        else:
                            frames.append(np.zeros((480, 640, 3), dtype=np.uint8))
                    
                    # Attendre entre les captures (sauf pour la dernière)
                    if i < num_captures - 1:
                        time.sleep(interval_seconds)
            elif isinstance(video_source, str):
                # URL ou chemin de fichier
                video_cap = cv2.VideoCapture(video_source)
                if not video_cap.isOpened():
                    logger.error(f"Impossible d'ouvrir la source vidéo: {video_source}")
                    return []
                frames = self._capture_frames(video_cap, num_captures, interval_seconds)
                video_cap.release()
            elif hasattr(video_source, 'read'):
                # Objet VideoCapture
                frames = self._capture_frames(video_source, num_captures, interval_seconds)
            else:
                logger.error(f"Type de source vidéo non supporté: {type(video_source)}")
                return []
            
            # Capturer et analyser chaque frame
            for i, frame in enumerate(frames):
                try:
                    # Calculer le numéro de séquence (en commençant après les captures existantes)
                    sequence_number = start_sequence + i
                    
                    # Analyser avec YOLO
                    detections = self._analyze_with_yolo(frame)
                    
                    # Dessiner les détections sur l'image
                    annotated_frame = self._draw_detections(frame, detections)
                    
                    # Convertir en base64
                    image_base64 = self._frame_to_base64(annotated_frame)
                    
                    # Créer la capture avec le numéro de séquence calculé
                    capture = IncidentCapture.objects.create(
                        incident=incident,
                        image_data=image_base64,
                        sequence_number=sequence_number,
                        detection_overlay={
                            'detections': detections,
                            'camera_id': camera.id,
                            'camera_name': camera.name,
                            'timestamp': timezone.now().isoformat(),
                            'total_detections': len(detections)
                        },
                        has_detections=len(detections) > 0,
                        detection_count=len(detections)
                    )
                    
                    captures.append(capture)
                    logger.info(f"✅ Capture #{i+1} créée (séquence #{sequence_number}) avec {len(detections)} détection(s)")
                    
                except Exception as e:
                    logger.error(f"Erreur lors de la capture #{i+1}: {e}")
                    continue
            
            logger.info(f"📸 Séquence complète: {len(captures)}/{num_captures} captures créées")
            
            return captures
            
        except ObjectDoesNotExist:
            logger.error(f"Incident {incident_id} introuvable")
            return []
        except Exception as e:
            logger.exception(f"Erreur dans capture_incident_sequence: {e}")
            return []
    
    def _capture_frames(self, video_cap, num_captures: int, interval_seconds: float) -> List[np.ndarray]:
        """Capture plusieurs frames depuis une source vidéo en utilisant grab() + retrieve()"""
        frames = []
        
        for i in range(num_captures):
            try:
                # Utiliser grab() + retrieve() au lieu de read()
                if hasattr(video_cap, 'grab') and video_cap.grab():
                    ret, frame = video_cap.retrieve()
                else:
                    ret, frame = video_cap.read()
                
                if ret and frame is not None:
                    frames.append(frame.copy())
                else:
                    # Si on ne peut plus lire, réutiliser la dernière frame
                    if frames:
                        frames.append(frames[-1].copy())
                    else:
                        # Frame noire par défaut
                        frames.append(np.zeros((480, 640, 3), dtype=np.uint8))
            except Exception as e:
                logger.warning(f"⚠️ Erreur capture frame {i+1}: {e}")
                if frames:
                    frames.append(frames[-1].copy())
                else:
                    frames.append(np.zeros((480, 640, 3), dtype=np.uint8))
            
            # CORRECTION : Attendre 0,5s entre les captures (sauf pour la dernière)
            if i < num_captures - 1:
                time.sleep(interval_seconds)  # Utiliser l'intervalle passé en paramètre (0,5s par défaut)
        
        return frames
    
    def _analyze_with_yolo(self, frame: np.ndarray) -> List[Dict]:
        """
        Analyse une image avec YOLO pour les superpositions
        
        Args:
            frame: Image numpy array (BGR)
            
        Returns:
            Liste de détections avec bbox, confiance, type
        """
        if not self.yolo_model:
            return []
        
        try:
            results = self.yolo_model(frame, verbose=False, conf=0.4)
            detections = []
            
            for result in results:
                if result.boxes is not None:
                    for box in result.boxes:
                        cls_id = int(box.cls[0])
                        confidence = float(box.conf[0])
                        class_name = self.yolo_model.names[cls_id]
                        
                        # Extraire les coordonnées
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        
                        # Obtenir la couleur pour ce type
                        color = self.color_map.get(class_name, self.color_map['default'])
                        
                        detection = {
                            'type': class_name,
                            'confidence': round(confidence, 3),
                            'bbox': {
                                'x1': float(x1),
                                'y1': float(y1),
                                'x2': float(x2),
                                'y2': float(y2),
                                'width': float(x2 - x1),
                                'height': float(y2 - y1)
                            },
                            'color': {
                                'r': int(color[2]),
                                'g': int(color[1]),
                                'b': int(color[0])
                            }
                        }
                        
                        detections.append(detection)
            
            return detections
            
        except Exception as e:
            logger.error(f"Erreur analyse YOLO: {e}")
            return []
    
    def _draw_detections(self, frame: np.ndarray, detections: List[Dict]) -> np.ndarray:
        """
        Dessine les détections YOLO sur l'image
        
        Args:
            frame: Image originale
            detections: Liste de détections
            
        Returns:
            Image annotée
        """
        annotated = frame.copy()
        
        for det in detections:
            bbox = det['bbox']
            x1, y1, x2, y2 = int(bbox['x1']), int(bbox['y1']), int(bbox['x2']), int(bbox['y2'])
            color = det['color']
            color_bgr = (color['b'], color['g'], color['r'])
            
            # Dessiner le rectangle
            cv2.rectangle(annotated, (x1, y1), (x2, y2), color_bgr, 2)
            
            # Dessiner le label
            label = f"{det['type']} {det['confidence']:.1%}"
            font = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.6
            thickness = 2
            
            # Taille du texte
            (text_width, text_height), baseline = cv2.getTextSize(
                label, font, font_scale, thickness
            )
            
            # Rectangle de fond pour le texte
            cv2.rectangle(
                annotated,
                (x1, y1 - text_height - baseline - 5),
                (x1 + text_width, y1),
                color_bgr,
                -1
            )
            
            # Texte
            cv2.putText(
                annotated,
                label,
                (x1, y1 - baseline - 2),
                font,
                font_scale,
                (255, 255, 255),
                thickness
            )
        
        return annotated
    
    def _frame_to_base64(self, frame: np.ndarray, quality: int = 85) -> str:
        """
        Convertit un frame numpy en base64
        
        Args:
            frame: Image numpy array
            quality: Qualité JPEG (1-100)
            
        Returns:
            String base64
        """
        try:
            # Encoder en JPEG
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
            success, buffer = cv2.imencode('.jpg', frame, encode_param)
            
            if not success:
                logger.error("Erreur encodage image")
                return ""
            
            # Convertir en base64
            image_base64 = base64.b64encode(buffer).decode('utf-8')
            return image_base64
            
        except Exception as e:
            logger.error(f"Erreur conversion frame to base64: {e}")
            return ""
    
    def capture_from_yolo_frame(self, 
                                incident_id: int, 
                                yolo_frame: Optional[np.ndarray],
                                num_captures: int = 5) -> List[IncidentCapture]:
        """
        Crée les captures DIRECTEMENT depuis l'image YOLO originale
        Sans ouvrir la caméra USB
        
        Args:
            incident_id: ID de l'incident
            yolo_frame: Image YOLO (numpy array BGR ou RGB)
            num_captures: Nombre de captures à créer (default: 5)
        
        Returns:
            Liste des captures créées
        """
        logger.info(f"📸 capture_from_yolo_frame: incident {incident_id}, frame shape: {yolo_frame.shape if yolo_frame is not None else 'None'}")
        
        try:
            # Vérifier l'incident
            from .models import Incident
            incident = Incident.objects.get(id=incident_id)
            camera = incident.camera
            
            captures_data = []
            
            # Convertir en RGB si nécessaire
            if yolo_frame is None:
                logger.warning("⚠️ yolo_frame est None, création image test")
                yolo_frame = self._create_test_frame(incident_id, camera, "Image YOLO manquante")
            
            # S'assurer que c'est en RGB
            if len(yolo_frame.shape) == 3:
                if yolo_frame.shape[2] == 3:
                    # Vérifier si c'est BGR (OpenCV par défaut)
                    if yolo_frame[0, 0, 0] > yolo_frame[0, 0, 2]:  # B > R = BGR
                        frame_rgb = cv2.cvtColor(yolo_frame, cv2.COLOR_BGR2RGB)
                    else:
                        frame_rgb = yolo_frame.copy()
                else:
                    frame_rgb = yolo_frame.copy()
            else:
                frame_rgb = yolo_frame.copy()
            
            # Vérifier les captures existantes pour déterminer le prochain numéro de séquence
            from .models import IncidentCapture
            existing_captures = IncidentCapture.objects.filter(incident_id=incident_id)
            max_sequence = existing_captures.aggregate(Max('sequence_number'))['sequence_number__max'] or 0
            start_sequence = max_sequence + 1
            
            logger.info(f"📸 Captures existantes: {existing_captures.count()}, prochain numéro: {start_sequence}")
            
            # Créer des variations légères pour chaque capture avec décalage minimal
            for i in range(num_captures):
                # CORRECTION : Décalage minimal (0,05s) pour accélérer, seulement pour éviter conflits DB
                if i > 0:
                    time.sleep(0.05)  # 50ms seulement
                    logger.debug(f"   Attente 0,05s avant capture {i+1}/{num_captures}...")
                
                sequence_number = start_sequence + i
                logger.info(f"📸 Création capture {i+1}/{num_captures} (séquence #{sequence_number}) depuis image YOLO")
                
                # Créer une variation légère de l'image
                if i == 0:
                    # Première capture = image originale
                    frame_variation = frame_rgb.copy()
                else:
                    # Variations suivantes = légères modifications
                    frame_variation = self._create_frame_variation(frame_rgb, i)
                
                # Sauvegarder la capture avec le numéro de séquence calculé
                capture_data = self.save_capture(incident_id, frame_variation, sequence_number)
                if capture_data:
                    captures_data.append(capture_data)
                    logger.info(f"✅ Capture {i+1} sauvegardée (séquence #{sequence_number})")
                else:
                    logger.warning(f"⚠️ Échec sauvegarde capture {i+1} (séquence #{sequence_number})")
            
            logger.info(f"✅ {len(captures_data)}/{num_captures} captures créées depuis image YOLO")
            return captures_data
            
        except Exception as e:
            logger.error(f"❌ Erreur capture_from_yolo_frame: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def _create_frame_variation(self, frame: np.ndarray, index: int) -> np.ndarray:
        """
        Crée une légère variation d'une image pour simuler une séquence
        
        Args:
            frame: Image originale (RGB)
            index: Index de la variation (0-4)
            
        Returns:
            Image modifiée (RGB)
        """
        try:
            # Vérifier que c'est une image valide avec 3 canaux
            if len(frame.shape) != 3 or frame.shape[2] != 3:
                logger.warning(f"⚠️ Frame invalide pour variation: shape={frame.shape}")
                return frame.copy()
            
            # Convertir RGB en BGR pour OpenCV
            frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            variation = frame_bgr.copy()
            
            # Appliquer des modifications légères selon l'index
            if index == 0:
                # Image originale, pas de modification
                pass
            elif index == 1:
                # Légère augmentation de luminosité
                variation = cv2.convertScaleAbs(variation, alpha=1.1, beta=5)
            elif index == 2:
                # Légère diminution de luminosité
                variation = cv2.convertScaleAbs(variation, alpha=0.95, beta=-5)
            elif index == 3:
                # Légère augmentation de contraste
                variation = cv2.convertScaleAbs(variation, alpha=1.05, beta=0)
            elif index == 4:
                # Légère diminution de contraste
                variation = cv2.convertScaleAbs(variation, alpha=0.98, beta=0)
            
            # Reconvertir en RGB
            variation = cv2.cvtColor(variation, cv2.COLOR_BGR2RGB)
            
            return variation
            
        except Exception as e:
            logger.warning(f"⚠️ Erreur création variation frame: {e}")
            return frame.copy()
    
    def save_capture(self, incident_id: int, frame: np.ndarray, sequence_number: int) -> Optional[IncidentCapture]:
        """
        Sauvegarde une capture d'incident - Version SÛRE avec vérifications
        
        Args:
            incident_id: ID de l'incident
            frame: Image numpy array (RGB)
            sequence_number: Numéro de séquence (1-5)
            
        Returns:
            IncidentCapture créé ou None si erreur
        """
        try:
            from .models import Incident, IncidentCapture
            
            # VÉRIFICATION 1 : L'incident existe-t-il ?
            try:
                incident = Incident.objects.get(id=incident_id)
                logger.info(f"📸 Sauvegarde capture pour incident #{incident_id} (séquence {sequence_number})")
            except Incident.DoesNotExist:
                logger.error(f"❌ ERREUR: Incident #{incident_id} n'existe pas")
                return None
            
            camera = incident.camera
            
            # VÉRIFICATION 2 : Le frame est-il valide ?
            if frame is None or not isinstance(frame, np.ndarray):
                logger.error(f"❌ ERREUR: Frame invalide pour incident #{incident_id}")
                return None
            
            # Vérifier que c'est une image valide avec 3 canaux
            if len(frame.shape) != 3 or frame.shape[2] != 3:
                logger.error(f"❌ ERREUR: Format frame invalide {frame.shape} pour incident #{incident_id}")
                return None
            
            # Convertir RGB en BGR pour OpenCV
            try:
                frame_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            except Exception as e:
                logger.error(f"❌ ERREUR conversion couleur: {e}")
                return None
            
            # Analyser avec YOLO pour les superpositions
            detections = self._analyze_with_yolo(frame_bgr)
            
            # Dessiner les détections sur l'image
            annotated_frame = self._draw_detections(frame_bgr, detections)
            
            # Encoder en base64
            try:
                image_base64 = self._frame_to_base64(annotated_frame)
                if not image_base64:
                    logger.error("❌ ERREUR: Échec encodage JPEG")
                    return None
            except Exception as e:
                logger.error(f"❌ ERREUR encodage JPEG: {e}")
                return None
            
            # CRÉER LA CAPTURE avec gestion d'erreur
            try:
                capture = IncidentCapture.objects.create(
                    incident=incident,  # Utiliser l'objet, pas l'ID
                    image_data=image_base64,
                    sequence_number=sequence_number,
                    detection_overlay={
                        'detections': detections,
                        'camera_id': camera.id,
                        'camera_name': camera.name,
                        'timestamp': timezone.now().isoformat(),
                        'total_detections': len(detections),
                        'source': 'yolo_frame'
                    },
                    has_detections=len(detections) > 0,
                    detection_count=len(detections)
                )
                
                logger.info(f"✅ Capture #{sequence_number} sauvegardée pour incident #{incident_id}")
                return capture
                
            except Exception as e:
                logger.error(f"❌ ERREUR création IncidentCapture: {e}")
                import traceback
                logger.error(traceback.format_exc())
                return None
            
        except Exception as e:
            logger.error(f"❌ Erreur save_capture: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def _create_test_frame(self, incident_id: int, camera: Camera, message: str = "Image de test") -> np.ndarray:
        """
        Crée un frame de test
        
        Args:
            incident_id: ID de l'incident
            camera: Objet Camera
            message: Message à afficher sur l'image
            
        Returns:
            Frame numpy array (RGB)
        """
        try:
            # Créer un frame de test en BGR (OpenCV par défaut)
            test_frame_bgr = np.zeros((480, 640, 3), dtype=np.uint8)
            test_frame_bgr.fill(50)  # Fond gris
            
            # Ajouter du texte (OpenCV utilise BGR)
            cv2.putText(test_frame_bgr, message, (150, 200),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(test_frame_bgr, f'Incident #{incident_id}', (180, 250),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)
            cv2.putText(test_frame_bgr, f'Camera: {camera.name}', (180, 300),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)
            
            # Dessiner une silhouette de personne (vert en BGR = (0, 255, 0))
            cv2.rectangle(test_frame_bgr, (200, 100), (400, 400), (0, 255, 0), 2)
            
            # Convertir BGR en RGB pour retour
            frame_rgb = cv2.cvtColor(test_frame_bgr, cv2.COLOR_BGR2RGB)
            
            return frame_rgb
            
        except Exception as e:
            logger.error(f"❌ Erreur _create_test_frame: {e}")
            # Retourner un frame noir par défaut (RGB)
            return np.zeros((480, 640, 3), dtype=np.uint8)
    
    def create_thumbnail(self, image_base64: str, max_size: int = 200) -> str:
        """
        Crée une miniature d'une image base64
        
        Args:
            image_base64: Image en base64
            max_size: Taille maximale (largeur ou hauteur)
            
        Returns:
            Miniature en base64
        """
        try:
            # Décoder l'image
            image_data = base64.b64decode(image_base64)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return ""
            
            # Calculer les nouvelles dimensions
            height, width = frame.shape[:2]
            if width > height:
                new_width = max_size
                new_height = int(height * (max_size / width))
            else:
                new_height = max_size
                new_width = int(width * (max_size / height))
            
            # Redimensionner
            thumbnail = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            # Reconvertir en base64
            return self._frame_to_base64(thumbnail, quality=70)
            
        except Exception as e:
            logger.error(f"Erreur création thumbnail: {e}")
            return ""


# Instance globale
capture_service = IntelligentCaptureService()








