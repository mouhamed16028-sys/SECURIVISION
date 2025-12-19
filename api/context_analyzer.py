"""
Service d'intelligence contextuelle pour différencier incidents réels vs normaux
"""
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, time as dt_time, timedelta
from django.utils import timezone
from django.db.models import Count, Q
from django.db.models.functions import TruncHour

from .models import Camera, AIDetection, Incident

logger = logging.getLogger(__name__)


class ContextAwareAnalyzer:
    """
    Analyseur contextuel intelligent qui différencie :
    - "Personne normale" vs "Intrusion réelle"
    - "Objet normal" vs "Objet suspect"
    Basé sur : heures, zones, comportements, historique
    """
    
    def __init__(self):
        """Initialise l'analyseur contextuel"""
        # Heures normales de travail (8h-18h)
        self.normal_hours_start = dt_time(8, 0)  # 8h00
        self.normal_hours_end = dt_time(18, 0)    # 18h00
        
        # Heures critiques (nuit)
        self.critical_hours_start = dt_time(22, 0)  # 22h00
        self.critical_hours_end = dt_time(6, 0)     # 6h00
        
        # Zones sensibles (à configurer par caméra)
        self.sensitive_zones = {}  # {camera_id: ['zone1', 'zone2']}
        
        # Seuil de temps pour objet abandonné (5 minutes)
        self.abandoned_object_threshold = 300  # secondes
        
    def is_real_incident(self, 
                        detection: Dict[str, Any], 
                        camera: Camera, 
                        current_time: Optional[datetime] = None) -> Tuple[bool, str]:
        """
        Détermine si une détection est un incident réel ou une activité normale.
        
        Args:
            detection: Dictionnaire avec type, confidence, bbox, etc.
            camera: Objet Camera
            current_time: Temps actuel (défaut: maintenant)
            
        Returns:
            Tuple (is_incident: bool, reason: str)
        """
        if current_time is None:
            current_time = timezone.now()
        
        detection_type = detection.get('type', '').lower()
        confidence = detection.get('confidence', 0.0)
        timestamp = detection.get('timestamp', current_time)
        
        # Règle 1: Vérifier l'heure de la détection
        current_hour = current_time.time()
        is_normal_hours = self._is_normal_hours(current_hour)
        is_critical_hours = self._is_critical_hours(current_hour)
        
        # Règle 2: Vérifier l'historique de la caméra
        recent_detections_count = self._get_recent_detections_count(camera, detection_type, minutes=30)
        is_common_activity = recent_detections_count > 5  # Plus de 5 détections = activité normale
        
        # Règle 3: Vérifier le type d'objet
        is_suspicious_object = self._is_suspicious_object(detection_type, detection)
        
        # Règle 4: Vérifier si objet abandonné
        is_abandoned = self._is_abandoned_object(camera, detection, current_time)
        
        # Règle 5: Vérifier le comportement (mouvement vs statique)
        is_moving = self._is_moving_object(camera, detection, current_time)
        
        # LOGIQUE DE DÉCISION
        
        # Cas 1: Objet suspect (arme, etc.) = TOUJOURS incident
        if is_suspicious_object:
            return True, f"Objet suspect détecté: {detection_type}"
        
        # Cas 2: Objet abandonné > 5 min = incident
        if is_abandoned:
            return True, f"Objet abandonné détecté depuis plus de {self.abandoned_object_threshold}s"
        
        # Cas 3: Personne pendant heures critiques (nuit) = incident
        if detection_type == 'person' and is_critical_hours:
            return True, f"Personne détectée pendant heures critiques ({current_hour.strftime('%H:%M')})"
        
        # Cas 4: Personne pendant heures normales avec activité commune = normal
        if detection_type == 'person' and is_normal_hours and is_common_activity:
            return False, f"Activité normale pendant heures de travail (détections fréquentes: {recent_detections_count})"
        
        # Cas 5: Personne pendant heures normales mais première détection = incident modéré
        if detection_type == 'person' and is_normal_hours and not is_common_activity:
            # Vérifier si c'est une zone sensible
            if self._is_sensitive_zone(camera, detection):
                return True, f"Personne détectée dans zone sensible pendant heures normales"
            else:
                # Confiance élevée = incident, confiance faible = normal
                if confidence >= 0.85:
                    return True, f"Personne détectée avec haute confiance ({confidence:.1%})"
                else:
                    return False, f"Personne détectée avec confiance modérée ({confidence:.1%}) - probablement normal"
        
        # Cas 6: Véhicules = normal sauf si comportement suspect
        if detection_type in ['car', 'truck', 'bus', 'motorcycle']:
            if is_moving:
                return False, f"Véhicule en mouvement - activité normale"
            else:
                # Véhicule stationné longtemps = suspect
                return True, f"Véhicule stationné suspect"
        
        # Cas 7: Objets (sacs, etc.) = normal sauf si abandonné
        if detection_type in ['bag', 'backpack', 'handbag', 'suitcase']:
            if is_abandoned:
                return True, f"Objet abandonné détecté"
            else:
                return False, f"Objet normal (porté ou en mouvement)"
        
        # Cas 8: Animaux = toujours normal
        if detection_type in ['dog', 'cat']:
            return False, f"Animal détecté - activité normale"
        
        # Par défaut: confiance élevée = incident, sinon normal
        if confidence >= 0.9:
            return True, f"Détection avec très haute confiance ({confidence:.1%})"
        elif confidence >= 0.7:
            return False, f"Détection avec confiance modérée ({confidence:.1%}) - probablement normal"
        else:
            return False, f"Détection avec faible confiance ({confidence:.1%}) - ignorée"
    
    def _is_normal_hours(self, current_time: dt_time) -> bool:
        """Vérifie si on est dans les heures normales de travail"""
        return self.normal_hours_start <= current_time <= self.normal_hours_end
    
    def _is_critical_hours(self, current_time: dt_time) -> bool:
        """Vérifie si on est dans les heures critiques (nuit)"""
        if self.critical_hours_start <= self.critical_hours_end:
            # Cas normal: 22h00 - 6h00 (le lendemain)
            return current_time >= self.critical_hours_start or current_time <= self.critical_hours_end
        else:
            # Cas qui traverse minuit
            return current_time >= self.critical_hours_start or current_time <= self.critical_hours_end
    
    def _get_recent_detections_count(self, camera: Camera, detection_type: str, minutes: int = 30) -> int:
        """Compte les détections récentes du même type sur la même caméra"""
        try:
            since = timezone.now() - timezone.timedelta(minutes=minutes)
            count = AIDetection.objects.filter(
                camera=camera,
                detection_type=detection_type,
                timestamp__gte=since
            ).count()
            return count
        except Exception as e:
            logger.warning(f"Erreur comptage détections récentes: {e}")
            return 0
    
    def _is_suspicious_object(self, detection_type: str, detection: Dict) -> bool:
        """Vérifie si l'objet détecté est suspect"""
        suspicious_types = ['knife', 'gun', 'weapon', 'bomb', 'explosive']
        return detection_type in suspicious_types
    
    def _is_abandoned_object(self, camera: Camera, detection: Dict, current_time: datetime) -> bool:
        """
        Vérifie si un objet est abandonné (même position depuis > 5 minutes)
        """
        try:
            detection_type = detection.get('type', '')
            bbox = detection.get('bbox', {})
            
            if not bbox:
                return False
            
            # Chercher des détections similaires (même type, position proche) récentes
            since = current_time - timedelta(seconds=self.abandoned_object_threshold)
            
            recent_similar = AIDetection.objects.filter(
                camera=camera,
                detection_type=detection_type,
                timestamp__gte=since,
                timestamp__lt=current_time
            )
            
            # Vérifier si la position est similaire (dans un rayon de 10% de l'image)
            tolerance = 0.1  # 10% de tolérance
            for old_detection in recent_similar:
                old_bbox = {
                    'x': old_detection.bbox_x,
                    'y': old_detection.bbox_y,
                    'width': old_detection.bbox_width,
                    'height': old_detection.bbox_height
                }
                
                # Calculer la distance entre les centres
                old_center_x = old_bbox['x'] + old_bbox['width'] / 2
                old_center_y = old_bbox['y'] + old_bbox['height'] / 2
                new_center_x = bbox.get('x', 0) + bbox.get('width', 0) / 2
                new_center_y = bbox.get('y', 0) + bbox.get('height', 0) / 2
                
                # Si la position est similaire, l'objet est probablement abandonné
                if abs(old_center_x - new_center_x) < tolerance and abs(old_center_y - new_center_y) < tolerance:
                    return True
            
            return False
            
        except Exception as e:
            logger.warning(f"Erreur vérification objet abandonné: {e}")
            return False
    
    def _is_moving_object(self, camera: Camera, detection: Dict, current_time: datetime) -> bool:
        """Vérifie si un objet est en mouvement"""
        try:
            detection_type = detection.get('type', '')
            bbox = detection.get('bbox', {})
            
            if not bbox:
                return True  # Par défaut, considérer comme en mouvement
            
            # Chercher des détections récentes du même type
            since = current_time - timedelta(seconds=10)  # 10 secondes
            
            recent = AIDetection.objects.filter(
                camera=camera,
                detection_type=detection_type,
                timestamp__gte=since,
                timestamp__lt=current_time
            ).order_by('-timestamp')[:1]
            
            if not recent.exists():
                return True  # Première détection = en mouvement
            
            # Comparer les positions
            old_detection = recent.first()
            old_center_x = old_detection.bbox_x + old_detection.bbox_width / 2
            old_center_y = old_detection.bbox_y + old_detection.bbox_height / 2
            new_center_x = bbox.get('x', 0) + bbox.get('width', 0) / 2
            new_center_y = bbox.get('y', 0) + bbox.get('height', 0) / 2
            
            # Si la position a changé significativement, l'objet bouge
            movement_threshold = 0.05  # 5% de l'image
            distance = ((old_center_x - new_center_x)**2 + (old_center_y - new_center_y)**2)**0.5
            
            return distance > movement_threshold
            
        except Exception as e:
            logger.warning(f"Erreur vérification mouvement: {e}")
            return True  # Par défaut, considérer comme en mouvement
    
    def _is_sensitive_zone(self, camera: Camera, detection: Dict) -> bool:
        """Vérifie si la détection est dans une zone sensible"""
        # TODO: Implémenter la logique de zones sensibles
        # Pour l'instant, retourner False (pas de zones configurées)
        return False
    
    def get_incident_severity(self, detection: Dict, camera: Camera) -> str:
        """
        Détermine la sévérité d'un incident (low, medium, high, critical)
        """
        is_incident, reason = self.is_real_incident(detection, camera)
        
        if not is_incident:
            return 'low'
        
        detection_type = detection.get('type', '').lower()
        confidence = detection.get('confidence', 0.0)
        current_time = timezone.now()
        current_hour = current_time.time()
        is_critical_hours = self._is_critical_hours(current_hour)
        
        # Critical: Armes, objets suspects
        if self._is_suspicious_object(detection_type, detection):
            return 'critical'
        
        # High: Personne pendant heures critiques
        if detection_type == 'person' and is_critical_hours:
            return 'high'
        
        # High: Objet abandonné
        if self._is_abandoned_object(camera, detection, current_time):
            return 'high'
        
        # Medium: Personne avec haute confiance pendant heures normales
        if detection_type == 'person' and confidence >= 0.85:
            return 'medium'
        
        # Low: Autres cas
        return 'low'


# Instance globale
context_analyzer = ContextAwareAnalyzer()

