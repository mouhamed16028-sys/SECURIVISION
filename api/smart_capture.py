"""
Système de capture séquentielle intelligente pour incidents
Prend 5 photos successives au lieu de vidéo lourde
"""
import logging
import base64
import io
import time
from typing import List, Dict, Optional, Any
from PIL import Image
import cv2
import numpy as np
from django.utils import timezone
from django.db import models

logger = logging.getLogger(__name__)


class SmartCapture:
    """
    Système de capture séquentielle intelligente
    Prend 5 photos à 2 secondes d'intervalle lors d'un incident
    Sauvegarde en base64 dans la base de données
    """
    
    def __init__(self):
        """Initialise le système de capture"""
        self.sequence_count = 5  # Nombre de photos dans la séquence
        self.interval_seconds = 2  # Intervalle entre les photos
        self.max_image_size = (1920, 1080)  # Taille max pour optimisation
        self.quality = 85  # Qualité JPEG (0-100)
    
    def capture_incident_sequence(self, 
                                  camera_source: Any, 
                                  incident: Any,
                                  initial_frame: Optional[np.ndarray] = None) -> Dict[str, Any]:
        """
        Capture une séquence de 5 photos pour un incident
        
        Args:
            camera_source: Source de la caméra (cv2.VideoCapture, URL, etc.)
            incident: Objet Incident Django
            initial_frame: Frame initiale (optionnel, si déjà capturée)
            
        Returns:
            Dictionnaire avec les photos en base64 et métadonnées
        """
        try:
            sequence = []
            timestamps = []
            
            # Ouvrir la source vidéo si nécessaire
            cap = None
            if initial_frame is None:
                cap = self._open_camera_source(camera_source)
                if cap is None:
                    logger.error(f"Impossible d'ouvrir la source caméra pour incident {incident.id}")
                    return {"error": "Impossible d'ouvrir la caméra", "photos": []}
            
            # Capturer la séquence
            for i in range(self.sequence_count):
                # Capturer une frame
                if initial_frame is not None and i == 0:
                    frame = initial_frame.copy()
                else:
                    if cap:
                        ret, frame = cap.read()
                        if not ret:
                            logger.warning(f"Impossible de capturer frame {i+1} pour incident {incident.id}")
                            break
                    else:
                        logger.warning(f"Pas de source vidéo disponible pour frame {i+1}")
                        break
                
                # Optimiser l'image
                frame = self._optimize_image(frame)
                
                # Convertir en base64
                photo_data = self._frame_to_base64(frame)
                
                # Enregistrer
                sequence.append({
                    "index": i + 1,
                    "data": photo_data,
                    "timestamp": timezone.now().isoformat()
                })
                timestamps.append(timezone.now())
                
                logger.info(f"Photo {i+1}/{self.sequence_count} capturée pour incident {incident.id}")
                
                # Attendre avant la prochaine capture (sauf pour la dernière)
                if i < self.sequence_count - 1:
                    time.sleep(self.interval_seconds)
            
            # Fermer la source si on l'a ouverte
            if cap:
                cap.release()
            
            # Sauvegarder dans la base de données
            self._save_sequence_to_db(incident, sequence)
            
            return {
                "incident_id": incident.id,
                "photos_count": len(sequence),
                "photos": sequence,
                "total_duration": (timestamps[-1] - timestamps[0]).total_seconds() if len(timestamps) > 1 else 0,
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur capture séquentielle: {e}")
            return {
                "error": str(e),
                "photos": []
            }
    
    def _open_camera_source(self, camera_source: Any):
        """Ouvre la source de la caméra"""
        try:
            # Si c'est déjà un VideoCapture
            if isinstance(camera_source, cv2.VideoCapture):
                return camera_source
            
            # Si c'est une URL ou un chemin
            if isinstance(camera_source, str):
                # Essayer comme URL IP
                if camera_source.startswith('http://') or camera_source.startswith('https://'):
                    return cv2.VideoCapture(camera_source)
                # Essayer comme index de caméra USB
                elif camera_source.isdigit():
                    return cv2.VideoCapture(int(camera_source))
                # Sinon, traiter comme chemin de fichier
                else:
                    return cv2.VideoCapture(camera_source)
            
            # Si c'est un objet Camera Django
            if hasattr(camera_source, 'ip_address'):
                # Construire l'URL RTSP ou HTTP
                ip = camera_source.ip_address
                # Essayer différents formats d'URL
                urls_to_try = [
                    f"http://{ip}/video",
                    f"http://{ip}:8080/video",
                    f"rtsp://{ip}/stream",
                    f"rtsp://admin:admin@{ip}/stream",
                ]
                
                for url in urls_to_try:
                    cap = cv2.VideoCapture(url)
                    if cap.isOpened():
                        return cap
                    cap.release()
            
            return None
            
        except Exception as e:
            logger.error(f"Erreur ouverture source caméra: {e}")
            return None
    
    def _optimize_image(self, frame: np.ndarray) -> np.ndarray:
        """Optimise l'image pour réduire la taille"""
        try:
            height, width = frame.shape[:2]
            max_width, max_height = self.max_image_size
            
            # Redimensionner si nécessaire
            if width > max_width or height > max_height:
                scale = min(max_width / width, max_height / height)
                new_width = int(width * scale)
                new_height = int(height * scale)
                frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            return frame
            
        except Exception as e:
            logger.warning(f"Erreur optimisation image: {e}")
            return frame
    
    def _frame_to_base64(self, frame: np.ndarray) -> str:
        """Convertit une frame OpenCV en base64"""
        try:
            # Convertir BGR (OpenCV) en RGB (PIL)
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            # Convertir en PIL Image
            pil_image = Image.fromarray(frame_rgb)
            
            # Compresser en JPEG
            buffer = io.BytesIO()
            pil_image.save(buffer, format='JPEG', quality=self.quality, optimize=True)
            
            # Encoder en base64
            image_bytes = buffer.getvalue()
            base64_str = base64.b64encode(image_bytes).decode('utf-8')
            
            return base64_str
            
        except Exception as e:
            logger.error(f"Erreur conversion base64: {e}")
            return ""
    
    def _save_sequence_to_db(self, incident: Any, sequence: List[Dict]):
        """Sauvegarde la séquence dans la base de données"""
        try:
            # Vérifier si le modèle IncidentPhoto existe
            try:
                from .models import IncidentPhoto
                
                # Supprimer les anciennes photos de cet incident
                IncidentPhoto.objects.filter(incident=incident).delete()
                
                # Créer les nouvelles photos
                for photo_data in sequence:
                    IncidentPhoto.objects.create(
                        incident=incident,
                        photo_index=photo_data['index'],
                        photo_data=photo_data['data'],
                        timestamp=timezone.now()
                    )
                
                logger.info(f"Séquence de {len(sequence)} photos sauvegardée pour incident {incident.id}")
                
            except ImportError:
                # Le modèle n'existe pas encore, on le créera plus tard
                logger.warning("Modèle IncidentPhoto non disponible - séquence non sauvegardée en DB")
                # Pour l'instant, on peut stocker dans le champ description de l'incident
                # (solution temporaire)
                if hasattr(incident, 'description'):
                    photo_count = len(sequence)
                    incident.description += f"\n[Capture séquentielle: {photo_count} photos]"
                    incident.save(update_fields=['description'])
            
        except Exception as e:
            logger.error(f"Erreur sauvegarde séquence: {e}")
    
    def get_incident_photos(self, incident: Any) -> List[Dict]:
        """Récupère les photos d'un incident"""
        try:
            from .models import IncidentPhoto
            
            photos = IncidentPhoto.objects.filter(
                incident=incident
            ).order_by('photo_index')
            
            return [
                {
                    "index": p.photo_index,
                    "data": p.photo_data,
                    "timestamp": p.timestamp.isoformat()
                }
                for p in photos
            ]
            
        except ImportError:
            logger.warning("Modèle IncidentPhoto non disponible")
            return []
        except Exception as e:
            logger.error(f"Erreur récupération photos: {e}")
            return []


# Instance globale
smart_capture = SmartCapture()





















