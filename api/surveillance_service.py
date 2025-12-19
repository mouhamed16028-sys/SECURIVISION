"""
Service de surveillance automatique en arrière-plan
"""
import cv2
import numpy as np
import time
import threading
import logging
from datetime import datetime
from django.utils import timezone
from django.conf import settings
from cameras.models import Camera
from backend.intelligence_engine import security_intelligence_engine
from .yolo_service import yolo_service

logger = logging.getLogger(__name__)

class AutomaticSurveillanceService:
    """Service de surveillance automatique qui tourne en arrière-plan"""
    
    def __init__(self):
        self.running = False
        self.thread = None
        self.camera_index = 0
        self.frame_interval = 10  # Analyser toutes les 10 frames
        self.incident_count = 0
        self.detection_count = 0
        self.last_incident_time = {}
        self.min_incident_interval = 60  # Minimum 60 secondes entre incidents
        
    def start(self, camera_index=0):
        """Démarre la surveillance automatique"""
        if self.running:
            logger.warning("Surveillance déjà en cours")
            return False
        
        if not yolo_service or not yolo_service.is_available():
            logger.error("Service YOLO non disponible")
            return False
        
        # Vérifier qu'il y a des caméras actives
        cameras = Camera.objects.filter(is_active=True)
        if not cameras.exists():
            logger.error("Aucune caméra active")
            return False
        
        self.camera_index = camera_index
        self.running = True
        self.thread = threading.Thread(target=self._surveillance_loop, daemon=True)
        self.thread.start()
        logger.info(f"Surveillance automatique démarrée (caméra USB {camera_index})")
        return True
    
    def stop(self):
        """Arrête la surveillance automatique"""
        if not self.running:
            return
        
        self.running = False
        if self.thread:
            self.thread.join(timeout=5)
        logger.info("Surveillance automatique arrêtée")
    
    def is_running(self):
        """Vérifie si la surveillance est en cours"""
        return self.running
    
    def get_stats(self):
        """Retourne les statistiques de surveillance"""
        return {
            'running': self.running,
            'detection_count': self.detection_count,
            'incident_count': self.incident_count,
            'camera_index': self.camera_index
        }
    
    def _surveillance_loop(self):
        """Boucle principale de surveillance"""
        cap = None
        frame_count = 0
        
        try:
            # Ouvrir la caméra
            cap = cv2.VideoCapture(self.camera_index)
            if not cap.isOpened():
                logger.error(f"Impossible d'ouvrir la caméra USB {self.camera_index}")
                self.running = False
                return
            
            logger.info(f"Caméra USB {self.camera_index} ouverte")
            
            # Récupérer les caméras actives
            cameras = list(Camera.objects.filter(is_active=True))
            if not cameras:
                logger.error("Aucune caméra active trouvée")
                self.running = False
                return
            
            # Utiliser la première caméra par défaut
            camera = cameras[0]
            logger.info(f"Surveillance active pour: {camera.name} ({camera.location})")
            
            while self.running:
                ret, frame = cap.read()
                if not ret:
                    logger.warning("Échec capture frame, nouvelle tentative...")
                    time.sleep(0.5)
                    continue
                
                frame_count += 1
                
                # Analyser toutes les N frames (pour performance)
                if frame_count % self.frame_interval == 0:
                    try:
                        # Convertir frame en bytes pour YOLO
                        _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
                        image_bytes = buffer.tobytes()
                        
                        # Analyser avec YOLO
                        detections = yolo_service.analyze_frame(
                            image_data=image_bytes,
                            camera_id=camera.id,
                            min_confidence=0.5
                        )
                        
                        # Traiter chaque détection de personne
                        for detection in detections:
                            if detection.get('type', '').lower() == 'person':
                                self.detection_count += 1
                                
                                # Créer la détection YOLO pour l'intelligence engine
                                yolo_detection = {
                                    'type': 'person',
                                    'confidence': detection.get('confidence', 0.5),
                                    'bbox': detection.get('bbox', [])
                                }
                                
                                # Traiter avec l'intelligence engine
                                incident_data = security_intelligence_engine.process_detection(
                                    yolo_detection=yolo_detection,
                                    camera=camera,
                                    timestamp=datetime.now(),
                                    yolo_frame=frame
                                )
                                
                                if incident_data:
                                    # Vérifier l'intervalle minimum entre incidents
                                    current_time = time.time()
                                    last_time = self.last_incident_time.get(camera.id, 0)
                                    
                                    if current_time - last_time >= self.min_incident_interval:
                                        self.incident_count += 1
                                        self.last_incident_time[camera.id] = current_time
                                        
                                        logger.info(f"🚨 INCIDENT #{self.incident_count} créé!")
                                        logger.info(f"   ID: {incident_data.get('id', 'N/A')}")
                                        logger.info(f"   Type: {incident_data.get('incident_type', 'N/A')}")
                                        logger.info(f"   Sévérité: {incident_data.get('severity', 'N/A')}")
                                        logger.info(f"   Caméra: {camera.name}")
                                        logger.info(f"   Zone: {camera.location}")
                                        
                                        # Les captures et emails sont déjà déclenchés dans process_detection
                                        # via _trigger_automatic_capture et trigger_email_notification
                    
                    except Exception as e:
                        logger.error(f"Erreur lors du traitement de la détection: {e}", exc_info=True)
                
                # Petite pause pour ne pas surcharger le CPU
                time.sleep(0.1)
        
        except Exception as e:
            logger.error(f"Erreur dans la boucle de surveillance: {e}", exc_info=True)
            self.running = False
        
        finally:
            if cap:
                cap.release()
            logger.info("Boucle de surveillance terminée")

# Instance globale du service
surveillance_service = AutomaticSurveillanceService()

