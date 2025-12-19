"""
Moteur d'intelligence contextuelle pour SECURIVISION
Transforme les détections YOLO brutes en incidents intelligents
"""
import logging
import threading
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, time as dt_time, timedelta
from django.utils import timezone
from django.db.models import Count, Q
from django.db import transaction
from django.conf import settings
import numpy as np

from .models import Camera, AIDetection, Incident
from .time_simulator import time_simulator

logger = logging.getLogger(__name__)

# Verrou global pour éviter les créations simultanées d'incidents
_incident_creation_lock = threading.Lock()


class BusinessRules:
    """
    Règles métier SIMPLIFIÉES - Seulement pour intrusion nocturne
    """
    
    def __init__(self):
        # UNIQUEMENT les règles essentielles
        self.critical_hours_start = getattr(settings, 'CRITICAL_HOURS_START', 22)  # 22h00
        self.critical_hours_end = getattr(settings, 'CRITICAL_HOURS_END', 6)      # 6h00
        self.min_confidence = getattr(settings, 'INTRUSION_MIN_CONFIDENCE', 0.6)  # 60%
        
        logger.info(f"✅ BusinessRules simplifiées : {self.critical_hours_start}h-{self.critical_hours_end}h = intrusion")
    
    def is_critical_hours(self, current_time: datetime) -> bool:
        """Vérifie si on est dans la plage d'heures critiques"""
        current_hour = current_time.hour
        
        # Si la plage traverse minuit (start > end), utiliser OR
        # Exemple : 22h-6h → heure >= 22 OU heure < 6
        # Si la plage est normale (start < end), utiliser AND
        # Exemple : 19h-22h → heure >= 19 ET heure < 22
        if self.critical_hours_start > self.critical_hours_end:
            # Plage qui traverse minuit (ex: 22h-6h)
            is_critical = current_hour >= self.critical_hours_start or current_hour < self.critical_hours_end
        else:
            # Plage normale (ex: 19h-22h)
            is_critical = current_hour >= self.critical_hours_start and current_hour < self.critical_hours_end
        
        logger.info(f"  Heure {current_hour}h → heures critiques ({self.critical_hours_start}h-{self.critical_hours_end}h) ? {is_critical}")
        return is_critical
    
    def is_restricted_zone(self, camera: Camera) -> bool:
        """SIMPLIFIÉ : Pour la nuit, toute zone est sensible"""
        # La nuit, toute détection est suspecte
        return True
    
    def is_real_incident(self, interpretation: Dict) -> bool:
        """UNE SEULE vérification : type INTRUSION et confiance suffisante"""
        incident_type = interpretation.get('type', '')
        confidence = float(interpretation.get('confidence', 0))
        
        is_valid = (
            incident_type == 'INTRUSION' and
            confidence >= self.min_confidence
        )
        
        logger.info(f"  Vérification incident: {incident_type}, confiance {confidence:.1%} → {'VALID' if is_valid else 'INVALID'}")
        return is_valid


# ============================================================================
# BehaviorTracker - COMMENTÉ (TROP COMPLEXE, NON UTILISÉ)
# ============================================================================
"""
class BehaviorTracker:
    # TROP COMPLEXE - COMMENTÉ POUR SIMPLIFICATION
    # Cette classe n'est pas utilisée dans les tests essentiels
    # Tracking comportemental pour détecter patterns suspects
    pass
"""


class ContextAnalyzer:
    """
    Analyseur de contexte SIMPLIFIÉ - Seulement pour heures critiques
    """
    
    def __init__(self, business_rules: BusinessRules):
        self.rules = business_rules
    
    def analyze(self, camera: Camera, timestamp: datetime) -> Dict[str, Any]:
        """
        Analyse le contexte SIMPLIFIÉ - Seulement heures critiques
        
        Returns:
            Dict avec: time_context, location_context
        """
        return {
            'time_context': {
                'is_critical_hours': self.rules.is_critical_hours(timestamp),
                'hour': timestamp.hour
            },
            'location_context': {
                'is_restricted_zone': self.rules.is_restricted_zone(camera),
                'camera_location': camera.location,
                'camera_name': camera.name
            },
            'camera_id': camera.id
        }


class SecurityIntelligenceEngine:
    """
    Moteur principal d'intelligence contextuelle
    Transforme les détections YOLO brutes en incidents intelligents
    """
    
    def __init__(self):
        self.business_rules = BusinessRules()
        self.context_analyzer = ContextAnalyzer(self.business_rules)
        # NE PAS initialiser BehaviorTracker (trop complexe, non utilisé)
        # self.behavior_tracker = BehaviorTracker()  # Commenté
        
        logger.info("✅ SecurityIntelligenceEngine simplifié initialisé")
    
    def process_detection(self, 
                         yolo_detection: Dict[str, Any],
                         camera: Camera,
                         timestamp: Optional[datetime] = None,
                         yolo_frame: Optional[np.ndarray] = None) -> Optional[Dict[str, Any]]:
        """
        VERSION SIMPLIFIÉE - Logique claire et directe
        """
        # 1. Vérifications basiques
        logger.info("=" * 60)
        logger.info("🔍 DÉBUT process_detection")
        logger.info(f"   Détection reçue: {yolo_detection}")
        
        detection_type = yolo_detection.get('type', '').lower()
        logger.info(f"   Type détection: {detection_type}")
        if detection_type != 'person':
            logger.info("❌ Ignoré: Pas une personne")
            logger.info("=" * 60)
            return None
        
        confidence = float(yolo_detection.get('confidence', 0))
        logger.info(f"   Confiance: {confidence:.1%}")
        if confidence < 0.5:
            logger.info(f"❌ Ignoré: Confiance trop faible ({confidence:.1%} < 50%)")
            logger.info("=" * 60)
            return None
        
        # 2. SIMPLIFICATION : Utiliser le temps simulé s'il est actif, sinon le timestamp fourni ou le temps réel
        # RÈGLE : Temps simulé > Timestamp fourni > Temps réel
        if time_simulator.simulation_time is not None:
            timestamp = time_simulator.simulation_time
            logger.info(f"⏰ Temps simulé utilisé: {timestamp.strftime('%H:%M:%S')} (heure: {timestamp.hour}h)")
        elif timestamp is None:
            timestamp = time_simulator.get_current_time()
            logger.info(f"⚠️ Timestamp None, utilisation time_simulator: {timestamp.strftime('%H:%M:%S')} (heure: {timestamp.hour}h)")
        else:
            logger.info(f"✅ Timestamp fourni utilisé: {timestamp.strftime('%H:%M:%S')} (heure: {timestamp.hour}h)")
        
        logger.info(f"🔍 process_detection: type={detection_type}, confidence={confidence:.1%}, timestamp={timestamp.strftime('%Y-%m-%d %H:%M:%S')} (heure: {timestamp.hour}h)")
        logger.info(f"   - Heure actuelle: {timestamp.hour}h")
        logger.info(f"   - Heures critiques (22h-6h): {self.business_rules.is_critical_hours(timestamp)}")
        logger.info(f"   - Confiance minimum requise: {self.business_rules.min_confidence:.1%}")
        
        # 3. Interpréter SIMPLEMENT
        interpretation = self._interpret_person_detection(
            yolo_detection, 
            {},  # Contexte minimal (sera recalculé dans _interpret_person_detection)
            timestamp,
            camera,  # Passer la caméra pour vérifier si c'est une zone privée
            yolo_frame  # Passer le frame pour la reconnaissance faciale
        )
        
        if interpretation:
            logger.info(f"✅ Interprétation créée: {interpretation.get('type')}, confiance: {interpretation.get('confidence', 0):.1%}")
            
            # 4. Vérifier si c'est un vrai incident
            is_real = self.business_rules.is_real_incident(interpretation)
            logger.info(f"🔍 is_real_incident: {is_real}")
            if not is_real:
                logger.warning(f"⚠️ Interprétation non validée - Type: {interpretation.get('type')}, Confiance: {interpretation.get('confidence', 0):.1%}, Min requise: {self.business_rules.min_confidence:.1%}")
            
            if is_real:
                try:
                    # CORRECTION : Créer l'incident d'abord, puis les captures séparément
                    # L'incident doit être créé même si les captures échouent
                    from django.db import transaction
                    
                    # 1. Créer l'incident dans une transaction
                    incident_data = None
                    with transaction.atomic():
                        incident_data = self._create_intelligent_incident(
                            interpretation, camera, timestamp
                        )
                        
                        # Vérifier que incident_data est bien créé
                        if not incident_data:
                            logger.error("❌ ERREUR: _create_intelligent_incident a retourné None")
                            raise Exception("Échec création incident")
                        
                        incident_id = incident_data.get('incident_id')
                        if not incident_id:
                            logger.error(f"❌ ERREUR: incident_data ne contient pas 'incident_id': {incident_data}")
                            raise Exception("Incident ID manquant")
                        
                        logger.info(f"✅ Incident #{incident_id} créé avec succès")
                        # La transaction se commit ici (incident sauvegardé)
                    
                    # 2. Créer les captures APRÈS (séparément, pour ne pas annuler l'incident si ça échoue)
                    # IMPORTANT : Créer les captures SEULEMENT pour les NOUVEAUX incidents, pas pour les incidents existants réutilisés
                    incident_id = incident_data.get('incident_id')
                    is_existing = incident_data.get('is_existing', False)
                    
                    if is_existing:
                        logger.info(f"🔄 Incident #{incident_id} est un incident existant réutilisé (anti-doublon)")
                        logger.info(f"   Les captures ont déjà été créées lors de la création initiale de l'incident")
                        logger.info(f"   Pas de nouvelle capture - évite les doublons")
                        # Ne pas créer de nouvelles captures pour un incident existant
                        return incident_data
                    
                    logger.info(f"📸 CRÉATION AUTOMATIQUE DE CAPTURES pour NOUVEL incident #{incident_id}...")
                    logger.info(f"   Les captures servent de preuve de la détection YOLO qui a déclenché l'incident")
                    
                    captures_created = []
                    try:
                        captures_created = self._create_captures_for_incident(
                            incident_id, camera, yolo_detection, yolo_frame
                        )
                        
                        if captures_created and len(captures_created) > 0:
                            logger.info(f"✅ {len(captures_created)} capture(s) créée(s) avec succès pour l'incident #{incident_id}")
                        else:
                            logger.warning(f"⚠️ Aucune capture créée par _create_captures_for_incident, création capture minimale...")
                            # FORCER la création d'au moins une capture
                            captures_created = self._force_create_minimal_capture(incident_id, camera)
                            
                    except Exception as capture_error:
                        logger.error(f"❌ ERREUR lors de la création des captures: {capture_error}")
                        logger.warning(f"⚠️ Tentative création capture minimale après erreur...")
                        import traceback
                        logger.error(traceback.format_exc())
                        # FORCER la création d'au moins une capture même en cas d'erreur
                        try:
                            captures_created = self._force_create_minimal_capture(incident_id, camera)
                        except Exception as force_error:
                            logger.error(f"❌ ERREUR CRITIQUE: Impossible de créer même une capture minimale: {force_error}")
                            captures_created = []
                    
                    # Vérification finale : au moins une capture doit être créée
                    if not captures_created or len(captures_created) == 0:
                        logger.error(f"❌ ERREUR CRITIQUE: Aucune capture créée pour l'incident #{incident_id}")
                        logger.error("   Tentative DERNIER RECOURS avec retry...")
                        # DERNIER RECOURS ABSOLU : Réessayer avec retry
                        import time
                        for retry in range(3):
                            try:
                                time.sleep(0.1 * (retry + 1))  # Délai progressif
                                captures_created = self._force_create_minimal_capture(incident_id, camera)
                                if captures_created and len(captures_created) > 0:
                                    logger.info(f"✅ SUCCÈS après retry {retry + 1}: {len(captures_created)} capture(s) créée(s)")
                                    break
                            except Exception as retry_error:
                                logger.error(f"❌ Retry {retry + 1} échoué: {retry_error}")
                                if retry == 2:  # Dernier retry
                                    logger.error("❌ TOUS LES RETRIES ONT ÉCHOUÉ - Incident créé SANS captures")
                    else:
                        logger.info(f"✅ Incident #{incident_id} créé avec {len(captures_created)} capture(s) automatique(s)")
                    
                    return incident_data
                    
                except Exception as create_error:
                    logger.error(f"❌ ERREUR lors de la création de l'incident: {create_error}")
                    import traceback
                    logger.error(traceback.format_exc())
                    return None
            else:
                logger.warning(f"⚠️ Interprétation non validée par is_real_incident")
                logger.warning(f"   Raison: Type={interpretation.get('type')}, Confiance={interpretation.get('confidence', 0):.1%}, Min={self.business_rules.min_confidence:.1%}")
        else:
            logger.info("❌ Aucune interprétation créée")
            logger.info("   Raison probable: Heures non critiques OU confiance insuffisante")
        
        logger.info("❌ Aucun incident créé - FIN process_detection")
        logger.info("=" * 60)
        return None
    
    def _interpret_person_detection(self, detection: Dict, context: Dict, timestamp: datetime, camera: Camera = None, yolo_frame: Optional[np.ndarray] = None) -> Optional[Dict]:
        """
        VERSION AVEC RECONNAISSANCE FACIALE - 4 CAS :
        1. Personne en zone privée NON AUTORISÉE → INTRUSION (à toute heure)
        2. Personne en zone privée AUTORISÉE → Pas d'incident
        3. Personne entre 22h et 6h → INTRUSION
        4. Personne autre heure → None (pas d'incident)
        """
        # IMPORTANT: Toujours utiliser le temps simulé s'il est actif, même si un timestamp est fourni
        if time_simulator.simulation_time is not None:
            timestamp = time_simulator.simulation_time
            logger.info(f"⏰ TEMPS SIMULÉ UTILISÉ dans _interpret_person_detection: {timestamp.strftime('%H:%M:%S')} (heure: {timestamp.hour}h)")
        
        confidence = float(detection.get('confidence', 0))
        current_hour = timestamp.hour
        
        logger.info(f"🔍 Analyse personne: {current_hour}h, confiance: {confidence:.1%}, min_required: {self.business_rules.min_confidence:.1%}")
        
        # VÉRIFICATION 1 : Zone privée ?
        is_private_zone = False
        if camera:
            try:
                # Vérifier si la caméra est en zone privée
                # Utiliser la méthode is_private_zone() si disponible (cameras/models.py)
                if hasattr(camera, 'is_private_zone'):
                    is_private_zone = camera.is_private_zone()
                # Sinon, vérifier directement dans location
                elif hasattr(camera, 'location'):
                    location_lower = (camera.location or '').lower()
                    is_private_zone = 'priv' in location_lower
                
                if is_private_zone:
                    logger.info(f"   - Zone privée détectée: {camera.location}")
            except Exception as e:
                logger.warning(f"⚠️ Erreur vérification zone privée: {e}")
        
        # VÉRIFICATION 2 : Heures critiques ?
        is_critical_hours = self.business_rules.is_critical_hours(timestamp)
        
        logger.info(f"   - Zone privée: {is_private_zone}")
        logger.info(f"   - Heures critiques ({current_hour}h): {is_critical_hours}")
        logger.info(f"   - Confiance suffisante ({confidence:.1%} >= {self.business_rules.min_confidence:.1%}): {confidence >= self.business_rules.min_confidence}")
        
        # CAS 1 : ZONE PRIVÉE → Ne pas traiter ici, laisser le nouveau système le faire
        # Le nouveau système backend.intelligence_engine gère la zone privée avec la logique complète
        if is_private_zone:
            logger.info(f"🔒 Zone privée détectée - Délégué au nouveau système (backend.intelligence_engine)")
            logger.info(f"   Le nouveau système gère: reconnaissance faciale, heures 8h-18h, etc.")
            return None  # Ne pas créer d'incident ici, laisser surveillance_service le faire
        
        # CAS 2 : HEURES CRITIQUES (22h-6h) → INTRUSION
        if is_critical_hours and confidence >= self.business_rules.min_confidence:
            logger.info(f"✅ INTRUSION NOCTURNE détectée: {current_hour}h, confiance {confidence:.1%}")
            
            return {
                'type': 'INTRUSION',
                'reason': f"Personne détectée pendant heures critiques ({current_hour}h)",
                'severity': 'HIGH',
                'confidence': confidence,
                'context': {
                    'hour': current_hour,
                    'is_night': True,
                    'confidence': confidence
                }
            }
        
        # CAS 3 : PAS D'INCIDENT
        if not is_critical_hours:
            reason = f"Heures normales ({current_hour}h n'est pas entre 22h-6h)"
        else:
            reason = f"Confiance trop faible ({confidence:.1%} < {self.business_rules.min_confidence:.1%})"
        logger.warning(f"❌ Pas d'incident: {reason}")
        return None
    
    def _interpret_object_detection(self, detection: Dict, context: Dict, timestamp: datetime) -> Optional[Dict]:
        """
        NON UTILISÉ - Commenté pour simplification
        """
        # NON UTILISÉ - Commenté pour simplification
        return None
    
    def _interpret_generic_detection(self, detection: Dict, context: Dict, timestamp: datetime) -> Optional[Dict]:
        """
        NON UTILISÉ - Commenté pour simplification
        """
        # NON UTILISÉ - Commenté pour simplification
        return None
    
    def _create_intelligent_incident(self, interpretation: Dict, camera: Camera, timestamp: datetime) -> Dict[str, Any]:
        """
        Crée un incident intelligent à partir d'une interprétation
        Retourne aussi l'ID de l'incident créé pour la capture automatique
        
        NOTE: Le timestamp passé est utilisé pour l'analyse (heures critiques).
        L'incident est TOUJOURS créé avec le temps RÉEL de création (pas le temps simulé),
        converti en fuseau horaire Africa/Casablanca pour l'affichage.
        Exemple: Si on simule 23h à 17h16, l'incident affichera 17h16 (heure réelle).
        
        PROTECTION CONTRE DOUBLONS: Vérifie s'il existe déjà un incident récent (5 minutes)
        pour la même caméra et le même type, pour éviter les doublons.
        Utilise un verrou (lock) pour éviter les race conditions lors de créations simultanées.
        """
        from .models import Incident
        from django.utils import timezone
        from datetime import timedelta
        try:
            import pytz
            PYTZ_AVAILABLE = True
        except ImportError:
            PYTZ_AVAILABLE = False
            logger.warning("⚠️ pytz non disponible, utilisation timezone Django par défaut")
        
        try:
            # TOUJOURS utiliser le temps RÉEL de création pour l'incident
            # Le temps simulé est utilisé uniquement pour l'analyse (déterminer heures critiques)
            # Mais l'incident doit afficher l'heure réelle de création
            real_timestamp = timezone.now()
            
            # Vérifier que l'interprétation contient les champs nécessaires AVANT tout
            if not interpretation or 'type' not in interpretation:
                logger.error(f"❌ ERREUR: interpretation invalide ou incomplète: {interpretation}")
                raise ValueError("Interprétation invalide: 'type' manquant")
            
            # IMPORTANT: Mapper le type d'interprétation au type d'incident Django AVANT la vérification
            interpretation_type = interpretation.get('type', '')
            if not interpretation_type:
                logger.error(f"❌ ERREUR: interpretation_type vide: {interpretation}")
                raise ValueError("Interprétation invalide: 'type' est vide")
            
            incident_type = self._map_interpretation_to_incident_type(interpretation_type)
            time_threshold = real_timestamp - timedelta(seconds=120)  # 2 minutes (120 secondes) pour éviter les doublons
            
            # 🔥 PROTECTION CONTRE DOUBLONS avec retry pour éviter "database is locked"
            # OPTIMISATION : Réduire les retries pour améliorer la fluidité
            max_retries = 3  # Réduit de 5 à 3 pour fluidité
            retry_delay = 0.1  # Réduit à 100ms pour fluidité
            
            # Vérifier si on utilise SQLite pour ajuster les paramètres
            try:
                from django.db import connection
                is_sqlite = 'sqlite' in connection.settings_dict.get('ENGINE', '').lower()
                if is_sqlite:
                    max_retries = 4  # Réduit de 7 à 4 pour fluidité
                    retry_delay = 0.15  # Réduit à 150ms pour fluidité
                    logger.debug("🔧 SQLite détecté, paramètres retry optimisés")
            except:
                pass
            
            for attempt in range(max_retries):
                try:
                    # OPTIMISATION : Chercher seulement le plus récent avec select_related et limit
                    # Utiliser only() pour ne charger que les champs nécessaires
                    recent_incidents = Incident.objects.only(
                        'id', 'timestamp', 'incident_type', 'status'
                    ).filter(
                        camera=camera,
                        incident_type=incident_type,
                        timestamp__gte=time_threshold,
                        status='detected'
                    ).order_by('-timestamp')[:1]  # Limiter à 1 résultat pour réduire la charge
                    
                    if recent_incidents.exists():
                        # Trouver le PLUS RÉCENT
                        most_recent = recent_incidents.first()
                        if most_recent:
                            elapsed_seconds = (real_timestamp - most_recent.timestamp).total_seconds()
                            
                            logger.info(f"🔄 Incident récent #{most_recent.id} trouvé (créé il y a {elapsed_seconds:.1f}s)")
                            
                            # 🔥 RÈGLE STRICTE : Si moins de 2 minutes (120 secondes), retourner l'existant
                            if elapsed_seconds < 120:
                                elapsed_minutes = elapsed_seconds / 60
                                logger.info(f"🛑 DOUBLON BLOQUÉ: Utilisation incident #{most_recent.id} (anti-doublon 2min - créé il y a {elapsed_minutes:.1f}min)")
                                # Retourner l'incident existant au lieu d'en créer un nouveau
                                return {
                                    'incident_id': most_recent.id,
                                    'incident_type': most_recent.incident_type,
                                    'description': most_recent.description,
                                    'severity': getattr(most_recent, 'severity', 'high'),
                                    'confidence': interpretation.get('confidence', 0.0),
                                    'timestamp': most_recent.timestamp,
                                    'is_existing': True,
                                    'camera': camera,
                                    'message': f'Incident existant #{most_recent.id} réutilisé (anti-doublon 2min)'
                                }
                    
                    # Si aucun incident récent, créer un nouveau dans une transaction atomique courte
                    with transaction.atomic():
                        # Convertir en fuseau horaire Africa/Casablanca pour l'affichage (logging uniquement)
                        if PYTZ_AVAILABLE:
                            try:
                                casablanca_tz = pytz.timezone('Africa/Casablanca')
                                real_timestamp_tz = real_timestamp.astimezone(casablanca_tz)
                                logger.info(f"⏰ Incident créé avec temps réel converti en Africa/Casablanca: {real_timestamp_tz.strftime('%Y-%m-%d %H:%M:%S %Z')}")
                            except Exception as tz_error:
                                logger.warning(f"⚠️ Erreur conversion timezone: {tz_error}")
                                logger.info(f"⏰ Incident créé avec temps réel: {real_timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                        else:
                            logger.info(f"⏰ Incident créé avec temps réel: {real_timestamp.strftime('%Y-%m-%d %H:%M:%S')} (pytz non disponible)")
                        
                        # Log du temps simulé si disponible (time_simulator est déjà importé en haut du fichier)
                        try:
                            if hasattr(time_simulator, 'simulation_time') and time_simulator.simulation_time is not None:
                                simulated_time = time_simulator.simulation_time
                                logger.info(f"   (Temps simulé utilisé pour analyse: {simulated_time.strftime('%H:%M:%S')})")
                        except Exception as sim_error:
                            logger.debug(f"Temps simulé non disponible: {sim_error}")
                        
                        # S'assurer que 'description' existe
                        description = interpretation.get('reason', '') or interpretation.get('description', '')
                        
                        if not description:
                            # Créer une description par défaut
                            interpretation_type = interpretation.get('type', '')
                            description = f"Incident de type {interpretation_type} détecté"
                            logger.warning(f"⚠️ Description manquante, création par défaut: {description}")
                        
                        # S'assurer que description est une string valide
                        if not description or not isinstance(description, str):
                            description = f"Incident de type {interpretation.get('type', 'unknown')} détecté"
                        
                        logger.info(f"🔨 Création incident: type={incident_type}, description={description[:50] if description else 'N/A'}...")
                        
                        # Créer l'incident dans la base de données avec le temps réel (dans la transaction)
                        # CORRECTION : Retry supplémentaire pour la création d'incident
                        severity = interpretation.get('severity', 'HIGH')
                        # Mapper severity si nécessaire (gérer le cas où severity est None ou non-string)
                        if severity is None:
                            severity = 'HIGH'
                        severity_str = str(severity).upper() if severity else 'HIGH'
                        severity_map = {
                            'HIGH': 'high',
                            'MEDIUM': 'medium',
                            'LOW': 'low',
                            'CRITICAL': 'critical'
                        }
                        severity_db = severity_map.get(severity_str, 'high')
                        
                        # OPTIMISATION : Retry spécifique pour Incident.objects.create()
                        # Réduire les retries pour améliorer la fluidité
                        incident = None
                        create_retries = 3  # Réduit pour fluidité
                        create_delay = 0.1  # Réduit pour fluidité
                        
                        try:
                            from django.db import connection
                            is_sqlite = 'sqlite' in connection.settings_dict.get('ENGINE', '').lower()
                            if is_sqlite:
                                create_retries = 4  # Réduit de 7 à 4 pour fluidité
                                create_delay = 0.15  # Réduit pour fluidité
                        except:
                            pass
                        
                        for create_attempt in range(create_retries):
                            try:
                                incident = Incident.objects.create(
                                    camera=camera,
                                    incident_type=incident_type,
                                    description=description,
                                    timestamp=real_timestamp,
                                    status='detected',
                                    severity=severity_db
                                )
                                break  # Succès
                            except Exception as create_error:
                                error_msg = str(create_error).lower()
                                if 'locked' in error_msg and create_attempt < create_retries - 1:
                                    wait_time = create_delay * (create_attempt + 1)
                                    logger.warning(f"⚠️ DB verrouillée lors création incident (tentative {create_attempt + 1}/{create_retries}), attente {wait_time:.2f}s...")
                                    import time
                                    time.sleep(wait_time)
                                    continue
                                else:
                                    # Relancer l'erreur pour qu'elle soit gérée par le retry externe
                                    raise
                        
                        if incident is None:
                            raise Exception("Échec création incident après tous les retries")
                        
                        logger.info(f"✅ NOUVEL Incident #{incident.id} créé (pas de doublon récent)")
                        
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
                        
                        # Retourner immédiatement après création (sortir de la boucle de retry)
                        return {
                            'incident_id': incident.id,
                            'incident_type': incident.incident_type,
                            'description': incident.description,
                            'severity': incident.severity,
                            'confidence': interpretation.get('confidence', 0.0),
                            'context_data': interpretation.get('context', {}),
                            'timestamp': incident.timestamp,
                            'camera': camera
                        }
                
                except Exception as db_error:
                    error_msg = str(db_error).lower()
                    if 'locked' in error_msg and attempt < max_retries - 1:
                        wait_time = retry_delay * (attempt + 1)  # Backoff exponentiel
                        logger.warning(f"⚠️ Base de données verrouillée (tentative {attempt + 1}/{max_retries}), attente {wait_time:.2f}s...")
                        import time
                        time.sleep(wait_time)
                        continue
                    else:
                        # Si ce n'est pas un problème de verrouillage ou dernière tentative, relancer l'erreur
                        logger.error(f"❌ ERREUR création incident (tentative {attempt + 1}/{max_retries}): {db_error}")
                        raise
            
            # Si toutes les tentatives ont échoué
            raise Exception("Échec création incident après toutes les tentatives")
            
        except Exception as e:
            logger.error(f"❌ ERREUR lors de la création de l'incident: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise  # Re-lancer l'exception pour qu'elle soit gérée par l'appelant
    
    def _map_interpretation_to_incident_type(self, interpretation_type: str) -> str:
        """Mappe le type d'interprétation au type d'incident Django"""
        mapping = {
            'INTRUSION': 'intrusion',
            'OBJET_ABANDONNE': 'object',
            'COMPORTEMENT_SUSPECT': 'intrusion',
            'PRESENCE_APRES_HEURES': 'motion',
            'DETECTION_HAUTE_CONFIANCE': 'motion'
        }
        return mapping.get(interpretation_type, 'other')
    
    def _force_create_minimal_capture(self, incident_id: int, camera: Camera) -> List:
        """
        CORRECTION : Force la création de 5 captures minimales pour un incident.
        Cette méthode est appelée en dernier recours si toutes les autres méthodes échouent.
        
        Returns:
            Liste avec 5 captures (ou liste vide si échec total)
        """
        try:
            from .models import IncidentCapture, Incident
            import cv2
            import numpy as np
            import base64
            
            # Vérifier que l'incident existe
            try:
                incident = Incident.objects.get(id=incident_id)
            except Incident.DoesNotExist:
                logger.error(f"❌ ERREUR: Incident #{incident_id} n'existe pas pour capture minimale")
                return []
            
            logger.info(f"📸 Création de 10 captures minimales pour incident #{incident_id}...")
            
            captures = []
            import time
            
            # Créer 10 captures avec des variations légères et décalage minimal
            for i in range(10):
                # CORRECTION : Décalage minimal (0,05s) pour accélérer le processus
                if i > 0:
                    time.sleep(0.05)  # 50ms seulement pour éviter les conflits DB
                    logger.debug(f"   Attente 0,05s avant capture {i+1}/5...")
                # Créer une image de test simple avec variation
                test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                brightness = 30 + (i * 5)  # Variation de luminosité
                test_frame.fill(brightness)  # Fond avec variation
                
                # Ajouter du texte
                cv2.putText(test_frame, f"INCIDENT #{incident_id}", (100, 200),
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(test_frame, f"Camera: {camera.name}", (100, 250),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 255), 2)
                cv2.putText(test_frame, f"Capture {i+1}/10", (100, 300),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 255, 150), 2)
                cv2.putText(test_frame, f"Timestamp: {timezone.now().strftime('%Y-%m-%d %H:%M:%S')}", (100, 350),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)
                
                # Dessiner une silhouette de personne avec légère variation de position
                offset_x = i * 10
                cv2.rectangle(test_frame, (200 + offset_x, 100), (400 + offset_x, 400), (0, 255, 0), 2)
                
                # Encoder en base64
                encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 85]
                _, buffer = cv2.imencode('.jpg', test_frame, encode_param)
                image_base64 = base64.b64encode(buffer).decode('utf-8')
                
                # Créer la capture directement
                capture = IncidentCapture.objects.create(
                    incident=incident,
                    image_data=image_base64,
                    sequence_number=i + 1,  # Numéro de séquence 1-5
                    detection_overlay={
                        'source': 'minimal_capture',
                        'camera_id': camera.id,
                        'camera_name': camera.name,
                        'timestamp': timezone.now().isoformat(),
                        'sequence': i + 1
                    },
                    has_detections=False,
                    detection_count=0
                )
                
                captures.append(capture)
                logger.info(f"✅ Capture minimale {i+1}/10 créée (ID: {capture.id})")
            
            logger.info(f"✅ {len(captures)} capture(s) minimale(s) créée(s) pour incident #{incident_id}")
            return captures
            
        except Exception as e:
            logger.error(f"❌ ERREUR CRITIQUE lors de la création de capture minimale: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    def _create_captures_for_incident(self, incident_id: int, camera: Camera, detection: Dict, yolo_frame: Optional[np.ndarray] = None) -> List[Dict]:
        """
        Crée les captures pour un incident existant
        Retourne la liste des captures créées
        Si aucune capture n'est créée, retourne une liste vide (ce qui annulera la transaction)
        CORRECTION : Import circulaire résolu avec import lazy
        """
        try:
            # CORRECTION : Import lazy pour éviter import circulaire
            try:
                from .capture_service import capture_service
            except ImportError as import_error:
                logger.error(f"❌ ERREUR: capture_service non disponible: {import_error}")
                return []
            
            from .models import Incident
            import numpy as np
            
            # Vérifier que l'incident existe
            try:
                incident = Incident.objects.get(id=incident_id)
            except Incident.DoesNotExist:
                logger.error(f"❌ ERREUR: Incident #{incident_id} n'existe pas")
                return []
            
            captures_created = []
            video_source = None
            
            # PRIORITÉ 1 : TOUJOURS utiliser l'image YOLO originale en premier (PREUVE de la détection)
            # L'image YOLO est la preuve de la détection, elle doit être utilisée pour les captures
            # C'est l'image qui a déclenché l'incident, donc elle sert de preuve
            if yolo_frame is not None:
                logger.info(f"📸 CRÉATION CAPTURES DE PREUVE depuis image YOLO originale pour incident #{incident_id}")
                logger.info(f"   L'image YOLO est la preuve de la détection - elle sera utilisée pour les captures")
                logger.info(f"   Type yolo_frame: {type(yolo_frame)}, Shape: {yolo_frame.shape if hasattr(yolo_frame, 'shape') else 'N/A'}")
                try:
                    captures = capture_service.capture_from_yolo_frame(
                        incident_id=incident_id,
                        yolo_frame=yolo_frame,
                        num_captures=10  # 10 captures de preuve depuis l'image YOLO originale
                    )
                    
                    if captures and len(captures) > 0:
                        logger.info(f"✅ {len(captures)} capture(s) DE PREUVE créée(s) depuis l'image YOLO originale")
                        logger.info(f"   Ces captures servent de preuve de la détection qui a déclenché l'incident")
                        return captures
                    else:
                        logger.warning("⚠️ Aucune capture créée depuis YOLO (capture_service a retourné liste vide), fallback...")
                except Exception as yolo_capture_error:
                    logger.error(f"❌ ERREUR capture YOLO: {yolo_capture_error}, fallback...")
                    import traceback
                    logger.error(traceback.format_exc())
            
            # PRIORITÉ 2 : Si pas d'image YOLO, essayer la caméra USB (fallback)
            if yolo_frame is None:
                logger.warning("⚠️ yolo_frame est None, utilisation de la caméra USB comme fallback")
                logger.info(f"📹 Tentative d'utilisation de la caméra USB (device_index=0)")
                try:
                    try:
                        from .capture_service import usb_camera_singleton
                        if usb_camera_singleton is not None:
                            test_frame = usb_camera_singleton.read_frame(0)
                            if test_frame is not None and test_frame.size > 0:
                                video_source = "0"  # Utiliser le singleton USB
                                logger.info("📸 ✅ Caméra USB détectée et accessible, utilisation pour captures")
                            else:
                                logger.warning("⚠️ Caméra USB non accessible, fallback image test...")
                        else:
                            logger.warning("⚠️ usb_camera_singleton est None, fallback image test...")
                    except ImportError as import_error:
                        logger.warning(f"⚠️ capture_service non disponible: {import_error}, fallback image test...")
                except Exception as usb_error:
                    logger.warning(f"⚠️ Erreur test caméra USB: {usb_error}, fallback image test...")
            
            # PRIORITÉ 3 : Fallback - image de test (TOUJOURS créer au moins une capture)
            if video_source is None:
                logger.info(f"📸 Fallback: création image test pour incident #{incident_id}")
                try:
                    import cv2
                    # Convertir en RGB pour capture_from_yolo_frame
                    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                    test_frame.fill(50)  # Fond gris
                    cv2.putText(test_frame, f"INCIDENT #{incident_id}", (150, 200),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(test_frame, f"Camera: {camera.name}", (150, 240),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 255), 2)
                    cv2.putText(test_frame, "Capture automatique", (150, 280),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 255, 150), 2)
                    
                    # Convertir BGR en RGB pour capture_from_yolo_frame
                    test_frame_rgb = cv2.cvtColor(test_frame, cv2.COLOR_BGR2RGB)
                    
                    # Utiliser capture_from_yolo_frame avec l'image de test
                    captures = capture_service.capture_from_yolo_frame(
                        incident_id=incident_id,
                        yolo_frame=test_frame_rgb,
                        num_captures=10  # 10 captures de preuve
                    )
                    
                    if captures and len(captures) > 0:
                        logger.info(f"✅ {len(captures)} capture(s) de test créée(s)")
                        return captures
                    else:
                        logger.error("❌ Échec création captures test via capture_service, création directe...")
                        # Dernière tentative : créer directement 5 captures minimales
                        try:
                            from .models import IncidentCapture, Incident
                            import base64
                            
                            # Vérifier que l'incident existe
                            incident = Incident.objects.get(id=incident_id)
                            
                            captures = []
                            import time
                            # Créer 10 captures avec variations et décalage minimal
                            for i in range(10):
                                # CORRECTION : Décalage minimal (0,05s) pour accélérer le processus
                                if i > 0:
                                    time.sleep(0.05)  # 50ms seulement pour éviter les conflits DB
                                    logger.debug(f"   Attente 0,05s avant capture {i+1}/10...")
                                # Variation de luminosité
                                brightness = 50 + (i * 5)
                                test_frame_var = test_frame.copy()
                                test_frame_var.fill(brightness)
                                
                                # Réappliquer le texte
                                cv2.putText(test_frame_var, f"INCIDENT #{incident_id}", (150, 200),
                                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                                cv2.putText(test_frame_var, f"Camera: {camera.name}", (150, 240),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 255), 2)
                                cv2.putText(test_frame_var, f"Capture {i+1}/10", (150, 280),
                                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 255, 150), 2)
                                
                                _, buffer = cv2.imencode('.jpg', test_frame_var, [cv2.IMWRITE_JPEG_QUALITY, 85])
                                image_base64 = base64.b64encode(buffer).decode('utf-8')
                                
                                capture = IncidentCapture.objects.create(
                                    incident=incident,
                                    image_data=image_base64,
                                    sequence_number=i + 1,
                                    detection_overlay={
                                        'source': 'fallback_direct',
                                        'camera_id': camera.id,
                                        'camera_name': camera.name,
                                        'timestamp': timezone.now().isoformat(),
                                        'sequence': i + 1
                                    },
                                    has_detections=False,
                                    detection_count=0
                                )
                                captures.append(capture)
                                logger.info(f"✅ Capture minimale {i+1}/10 créée directement (ID: {capture.id})")
                            
                            logger.info(f"✅ {len(captures)} capture(s) minimale(s) créée(s) directement")
                            return captures
                        except Exception as direct_error:
                            logger.error(f"❌ Échec création capture directe: {direct_error}")
                            import traceback
                            logger.error(traceback.format_exc())
                        return []
                except Exception as e:
                    logger.error(f"❌ Échec création captures test: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    return []
            
            # Si on a une source vidéo (USB ou frame), utiliser capture_incident_sequence
            if video_source is not None:
                try:
                    captures = capture_service.capture_incident_sequence(
                        incident_id=incident_id,
                        video_source=video_source,
                        num_captures=10,  # 10 captures
                        interval_seconds=0.1  # Décalage réduit à 0,1s pour accélérer
                    )
                    
                    if captures and len(captures) > 0:
                        logger.info(f"✅ {len(captures)} capture(s) créée(s) depuis source vidéo")
                        return captures
                    else:
                        logger.error("❌ Aucune capture créée depuis source vidéo")
                        return []
                except Exception as video_error:
                    logger.error(f"❌ Erreur capture vidéo: {video_error}")
                    import traceback
                    logger.error(traceback.format_exc())
                    return []
            
            # Si on arrive ici, aucune capture n'a été créée
            logger.error("❌ Aucune méthode de capture n'a fonctionné - FORCER création minimale")
            # DERNIER RECOURS : Forcer la création de captures minimales
            try:
                captures = self._force_create_minimal_capture(incident_id, camera)
                if captures and len(captures) > 0:
                    logger.info(f"✅ {len(captures)} capture(s) minimale(s) créée(s) en dernier recours")
                    return captures
            except Exception as force_error:
                logger.error(f"❌ ERREUR CRITIQUE: Impossible de créer même une capture minimale en dernier recours: {force_error}")
                import traceback
                logger.error(traceback.format_exc())
            
            return []
            
        except Exception as e:
            logger.error(f"❌ ERREUR dans _create_captures_for_incident: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return []
    
    def _trigger_automatic_capture(self, incident_data: Dict, camera: Camera, detection: Dict, yolo_frame: Optional[np.ndarray] = None):
        """
        Déclenche automatiquement une capture séquentielle lors d'un incident
        Utilise l'image YOLO originale si disponible, sinon le singleton USB
        
        Args:
            incident_data: Données de l'incident créé
            camera: Caméra source
            detection: Détection YOLO qui a déclenché l'incident
            yolo_frame: Image YOLO originale (optionnel, prioritaire)
        """
        try:
            from .capture_service import capture_service
            from .models import Incident
            import numpy as np
            
            # Récupérer l'incident créé
            incident_id = incident_data.get('incident_id')
            if not incident_id:
                logger.warning("⚠️ Incident ID manquant pour capture automatique")
                return
            
            # ATTENDRE 1 seconde pour laisser l'incident être complètement créé en base
            import time
            time.sleep(1)
            
            # VÉRIFIER que l'incident existe vraiment
            try:
                incident = Incident.objects.get(id=incident_id)
                logger.info(f"📸 Vérification: Incident #{incident_id} existe, création captures...")
            except Incident.DoesNotExist:
                logger.error(f"❌ ERREUR: Incident #{incident_id} n'existe pas dans la base")
                return
            
            # PRIORITÉ 1 : Utiliser l'image YOLO originale si disponible
            if yolo_frame is not None:
                logger.info(f"📸 Tentative capture depuis image YOLO pour incident #{incident_id}")
                try:
                    captures = capture_service.capture_from_yolo_frame(
                        incident_id=incident_id,
                        yolo_frame=yolo_frame,
                        num_captures=5  # 5 captures par incident
                    )
                    
                    if captures and len(captures) > 0:
                        logger.info(f"✅ {len(captures)} capture(s) créée(s) depuis YOLO")
                        return
                    else:
                        logger.warning("⚠️ Aucune capture créée depuis YOLO, fallback...")
                except Exception as yolo_capture_error:
                    logger.warning(f"⚠️ Échec capture YOLO: {yolo_capture_error}, fallback...")
                    import traceback
                    logger.warning(traceback.format_exc())
            
            # PRIORITÉ 2 : Vérifier si un frame est dans la détection
            video_source = None
            if 'frame' in detection and isinstance(detection['frame'], np.ndarray):
                video_source = detection['frame']
                logger.info("📸 Frame disponible dans détection, utilisation pour captures")
            
            # PRIORITÉ 3 : Utiliser le singleton USB pour les caméras USB
            if video_source is None and (camera.ip_address == '127.0.0.1' or 'USB' in camera.name):
                video_source = "0"  # Passer comme string pour utiliser le singleton
                logger.info("📸 Utilisation du singleton USB pour la séquence de captures")
            elif video_source is None:
                # OPTION 2 : Fallback - image de test
                logger.info(f"📸 Fallback: création image test pour incident #{incident_id}")
                try:
                    import cv2
                    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                    cv2.putText(test_frame, f"INCIDENT #{incident_id}", (150, 200),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                    cv2.putText(test_frame, f"Camera: {camera.name}", (150, 240),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 255), 2)
                    cv2.putText(test_frame, "Capture automatique", (150, 280),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 255, 150), 2)
                    
                    # Utiliser capture_from_yolo_frame avec l'image de test
                    captures = capture_service.capture_from_yolo_frame(
                        incident_id=incident_id,
                        yolo_frame=test_frame,
                        num_captures=5  # 5 captures par incident
                    )
                    
                    if captures and len(captures) > 0:
                        logger.info(f"✅ {len(captures)} capture(s) de test créée(s)")
                        return
                    else:
                        logger.warning("⚠️ Échec création captures test")
                except Exception as e:
                    logger.warning(f"⚠️ Échec création captures test: {e}")
                    import traceback
                    logger.warning(traceback.format_exc())
                    return
            
            # Déclencher la capture séquentielle si on a une source vidéo
            if video_source is not None:
                logger.info(f"📸 Déclenchement capture automatique pour incident #{incident_id}")
                try:
                    captures = capture_service.capture_incident_sequence(
                        incident_id=incident_id,
                        video_source=video_source,
                        num_captures=10,  # 10 captures par incident
                        interval_seconds=0.1  # Intervalle réduit pour accélérer
                    )
                    
                    if captures:
                        logger.info(f"✅ {len(captures)} capture(s) créée(s) pour incident #{incident_id}")
                    else:
                        logger.warning(f"⚠️ Aucune capture créée pour incident #{incident_id}")
                except Exception as e:
                    logger.warning(f"⚠️ Erreur capture séquentielle: {e}")
                    import traceback
                    logger.warning(traceback.format_exc())
            
            # Ne pas fermer la source vidéo si c'est le singleton (il gère sa propre fermeture)
            if video_source and hasattr(video_source, 'release') and not isinstance(video_source, str):
                video_source.release()
                
        except Exception as e:
            logger.exception(f"Erreur lors de la capture automatique: {e}")
            # Ne pas faire échouer la création de l'incident si la capture échoue




# Instance globale
security_intelligence_engine = SecurityIntelligenceEngine()