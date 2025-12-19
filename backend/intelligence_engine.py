import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from api.models import Camera

# Importer les nouveaux services
try:
    from .face_recognition_service import face_recognition_service
    from .face_detector import FaceDetector
    from .insightface_service import get_insightface_service
    FACE_RECOGNITION_AVAILABLE = True
    INSIGHTFACE_AVAILABLE = True
except ImportError as e:
    logging.warning(f"Services de reconnaissance faciale non disponibles: {e}")
    FACE_RECOGNITION_AVAILABLE = False
    INSIGHTFACE_AVAILABLE = False
    face_recognition_service = None
    FaceDetector = None
    get_insightface_service = None

logger = logging.getLogger(__name__)


class BusinessRules:
    def __init__(self):
        # Charger les paramètres depuis SystemConfig
        from api.models import SystemConfig
        
        # Essayer de charger depuis config/zone_hours.py (configuration simple)
        try:
            import sys
            import os
            config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'zone_hours.py')
            if os.path.exists(config_path):
                # Importer le module de configuration
                import importlib.util
                spec = importlib.util.spec_from_file_location("zone_hours", config_path)
                zone_hours_config = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(zone_hours_config)
                
                # Utiliser les valeurs du fichier de configuration
                config_main_start = getattr(zone_hours_config, 'ZONE_PRINCIPALE_HEURE_DEBUT', None)
                config_main_end = getattr(zone_hours_config, 'ZONE_PRINCIPALE_HEURE_FIN', None)
                config_private_start = getattr(zone_hours_config, 'ZONE_PRIVEE_HEURE_DEBUT', None)
                config_private_end = getattr(zone_hours_config, 'ZONE_PRIVEE_HEURE_FIN', None)
                
                # Valeurs par défaut si le fichier n'existe pas ou si les valeurs ne sont pas définies
                default_main_start = config_main_start if config_main_start is not None else 22
                default_main_end = config_main_end if config_main_end is not None else 6
                default_private_start = config_private_start if config_private_start is not None else 8
                default_private_end = config_private_end if config_private_end is not None else 18
            else:
                # Fichier de configuration n'existe pas, utiliser les valeurs par défaut
                default_main_start = 22
                default_main_end = 6
                default_private_start = 8
                default_private_end = 18
        except Exception as e:
            logger.warning(f"Impossible de charger config/zone_hours.py: {e}, utilisation des valeurs par défaut")
            default_main_start = 22
            default_main_end = 6
            default_private_start = 8
            default_private_end = 18
        
        # Heures pour chaque zone (depuis SystemConfig ou config/zone_hours.py)
        main_start = SystemConfig.get_config('private_zone_main_hours_start', default_main_start)
        main_end = SystemConfig.get_config('private_zone_main_hours_end', default_main_end)
        private_start = SystemConfig.get_config('private_zone_hours_start', default_private_start)
        private_end = SystemConfig.get_config('private_zone_hours_end', default_private_end)
        
        self.MAIN_ZONE_HOURS = {
            'start': int(main_start),
            'end': int(main_end)
        }
        
        self.PRIVATE_ZONE_HOURS = {
            'start': int(private_start),
            'end': int(private_end)
        }
        
        # Seuils (avec valeurs par défaut)
        self.min_confidence = float(SystemConfig.get_config('private_zone_min_confidence', 0.6))
        self.face_recognition_threshold = float(SystemConfig.get_config('private_zone_face_recognition_threshold', 0.6))
        
        logger.info(f"BusinessRules initialisées:")
        logger.info(f"  - Zone principale: {self.MAIN_ZONE_HOURS['start']}h-{self.MAIN_ZONE_HOURS['end']}h")
        logger.info(f"  - Zone privée: {self.PRIVATE_ZONE_HOURS['start']}h-{self.PRIVATE_ZONE_HOURS['end']}h")
        logger.info(f"  - Seuil confiance: {self.min_confidence}")
        logger.info(f"  - Seuil reconnaissance: {self.face_recognition_threshold}")
        
        # Choix du moteur de reconnaissance
        # True: InsightFace (recommandé), False: FaceNet/MTCNN
        self.use_insightface = INSIGHTFACE_AVAILABLE and get_insightface_service is not None
        
        if self.use_insightface:
            try:
                self.face_service = get_insightface_service('buffalo_l')
                if self.face_service and self.face_service.app:
                    logger.info("✅ Utilisation InsightFace pour reconnaissance faciale")
                else:
                    logger.debug("InsightFace non disponible, utilisation du fallback")
                    self.face_service = None
                    self.use_insightface = False
            except Exception as e:
                logger.debug(f"Impossible d'initialiser InsightFace: {e}")
                self.face_service = None
                self.use_insightface = False
        
        # Initialiser le détecteur de visages (MTCNN/Haar) comme fallback
        if not self.use_insightface and FACE_RECOGNITION_AVAILABLE and FaceDetector:
            try:
                self.face_detector = FaceDetector(use_mtcnn=True)
                if self.face_detector.mtcnn_detector or self.face_detector.face_cascade:
                    logger.debug("Utilisation FaceDetector (MTCNN/Haar) pour reconnaissance faciale")
                else:
                    logger.warning("Aucun détecteur de visages disponible")
            except Exception as e:
                logger.debug(f"Impossible d'initialiser le détecteur de visages: {e}")
                self.face_detector = None
        else:
            self.face_detector = None
    
    def get_zone_hours(self, camera: Camera):
        """Retourne les heures selon la zone de la caméra (recharge dynamiquement depuis SystemConfig)"""
        from api.models import SystemConfig
        
        if camera.is_private_zone():
            # Recharger depuis SystemConfig pour avoir les valeurs à jour
            start = int(SystemConfig.get_config('private_zone_hours_start', 8))
            end = int(SystemConfig.get_config('private_zone_hours_end', 18))
            return {'start': start, 'end': end}
        else:  # Zone principale par défaut
            # Recharger depuis SystemConfig pour avoir les valeurs à jour
            start = int(SystemConfig.get_config('private_zone_main_hours_start', 22))
            end = int(SystemConfig.get_config('private_zone_main_hours_end', 6))
            return {'start': start, 'end': end}
    
    def is_restricted_time(self, timestamp: datetime, camera: Camera) -> bool:
        """
        Vérifie si c'est un temps restreint selon la zone
        Utilise le champ location de la caméra
        Recharge les heures dynamiquement depuis SystemConfig
        """
        current_hour = timestamp.hour
        
        # Recharger les heures depuis SystemConfig (pour avoir les valeurs à jour)
        hours = self.get_zone_hours(camera)
        start, end = hours['start'], hours['end']
        
        if camera.is_private_zone():
            # ZONE PRIVÉE : Hors 8h-18h = restreint
            if start <= end:
                # Plage normale (8h-18h)
                return current_hour < start or current_hour >= end
            else:
                # Plage qui dépasse minuit
                return current_hour < start and current_hour >= end
        
        else:  # Zone principale
            # ZONE PRINCIPALE : start-end = restreint (ex: 20h-6h)
            # Logique: current_hour >= start OU current_hour < end
            # Pour 20h-6h: 20h, 21h, 22h, 23h, 0h, 1h, 2h, 3h, 4h, 5h sont restreints
            return current_hour >= start or current_hour < end
    
    def is_person_authorized(self, face_data: Dict = None, camera=None) -> Tuple[bool, Optional[Dict]]:
        """
        Vraie vérification de reconnaissance faciale avec InsightFace ou fallback
        
        Args:
            face_data: Dict avec 'embedding' ou 'image'
        
        Returns:
            (is_authorized, person_info)
        """
        if face_data is None:
            return False, None
        
        # Utiliser InsightFace si disponible
        if self.use_insightface:
            return self._is_person_authorized_insightface(face_data)
        else:
            return self._is_person_authorized_fallback(face_data)
    
    def _is_person_authorized_insightface(self, face_data: Dict) -> Tuple[bool, Optional[Dict]]:
        """Vérification avec InsightFace - VRAIE reconnaissance faciale"""
        if not face_recognition_service:
            logger.warning("Service de reconnaissance faciale non disponible")
            return False, None
        
        # Si embedding fourni directement
        if 'embedding' in face_data:
            embedding = face_data['embedding']
            
            # Recharger les encodages si nécessaire (IMPORTANT pour avoir les dernières données)
            face_recognition_service.load_encodings()
            
            # VRAIE reconnaissance faciale - Chercher correspondance dans la base de données
            person, score = face_recognition_service.recognize_face(embedding)
            
            logger.info(f"Reconnaissance faciale: person={person}, score={score:.3f}, threshold={self.face_recognition_threshold}")
            
            if person and score >= self.face_recognition_threshold:
                person_info = {
                    'id': person.id,
                    'name': person.name,
                    'employee_id': person.employee_id,
                    'department': person.department,
                    'confidence': score
                }
                logger.info(f"✅ Personne autorisée reconnue: {person.name} (score: {score:.3f})")
                return True, person_info
            else:
                if person:
                    logger.info(f"⚠️ Personne trouvée mais score insuffisant: {score:.3f} < {self.face_recognition_threshold}")
                else:
                    logger.info(f"❌ Aucune personne reconnue (meilleur score: {score:.3f})")
        
        return False, None
    
    def _is_person_authorized_fallback(self, face_data: Dict) -> Tuple[bool, Optional[Dict]]:
        """Vérification avec méthode fallback (MTCNN/FaceDetector)"""
        if not FACE_RECOGNITION_AVAILABLE or face_recognition_service is None:
            logger.warning("Service de reconnaissance faciale non disponible")
            return False, None
        
        # Si embedding fourni directement
        if 'embedding' in face_data:
            embedding = face_data['embedding']
            
            # Recharger les encodages si nécessaire (IMPORTANT pour avoir les dernières données)
            face_recognition_service.load_encodings()
            
            # Utiliser recognize_face pour obtenir le score (comme dans _is_person_authorized_insightface)
            person, score = face_recognition_service.recognize_face(embedding)
            
            logger.info(f"Reconnaissance faciale (fallback): person={person}, score={score:.3f}, threshold={self.face_recognition_threshold}")
            
            if person and score >= self.face_recognition_threshold:
                person_info = {
                    'id': person.id,
                    'name': person.name,
                    'employee_id': person.employee_id,
                    'department': person.department,
                    'confidence': score
                }
                logger.info(f"✅ Personne autorisée reconnue: {person.name} (score: {score:.3f})")
                return True, person_info
            else:
                if person:
                    logger.info(f"⚠️ Personne trouvée mais score insuffisant: {score:.3f} < {self.face_recognition_threshold}")
                else:
                    logger.info(f"❌ Aucune personne reconnue (meilleur score: {score:.3f})")
            
            return False, None
        
        # Si image fournie, extraire embedding
        elif 'image' in face_data and self.face_detector:
            face_image = face_data['image']
            embedding = self.face_detector.get_face_embedding(face_image)
            
            if embedding:
                return self._is_person_authorized_fallback({'embedding': embedding})
        
        return False, None


class SecurityIntelligenceEngine:
    def __init__(self):
        self.business_rules = BusinessRules()
        # Simulateur de temps (si utilisé)
        self.time_simulator = None
        # Délai minimum entre incidents (par caméra) pour éviter l'enchaînement
        self.min_incident_interval = 30  # 30 secondes entre incidents (réduit de 60s pour permettre plus de réactivité)
        self.last_incident_time = {}  # {camera_id: timestamp}
    
    def process_detection(self, yolo_detection, camera, timestamp=None, yolo_frame=None, face_data=None):
        """
        Traite la détection avec extraction faciale pour zone privée
        """
        # Vérifications de base
        # Support à la fois 'type' et 'class' pour compatibilité
        detection_type = yolo_detection.get('type', yolo_detection.get('class', '')).lower()
        if detection_type != 'person':
            logger.info(f"Ignoré: Pas une personne (type={detection_type})")
            return None
        
        confidence = float(yolo_detection.get('confidence', 0))
        if confidence < 0.5:
            logger.info(f"Ignoré: Confiance trop faible ({confidence:.1%})")
            return None
        
        # Utiliser timestamp actuel si non fourni
        if timestamp is None:
            timestamp = datetime.now()
        
        # Utiliser temps simulé si disponible
        if hasattr(self, 'time_simulator') and self.time_simulator is not None:
            if hasattr(self.time_simulator, 'simulation_time') and self.time_simulator.simulation_time is not None:
                timestamp = self.time_simulator.simulation_time
        
        # Extraire le visage si zone privée et frame disponible
        # Ne réextraire que si face_data n'est pas déjà fourni
        if camera.is_private_zone() and yolo_frame is not None and (face_data is None or not face_data.get('embedding')):
            face_data = None
            extraction_errors = []
            
            try:
                # Utiliser InsightFace si disponible
                if self.business_rules.use_insightface and self.business_rules.face_service:
                    try:
                        # Utiliser InsightFace pour extraction et embedding
                        face_data = self.business_rules.face_service.extract_face_from_yolo(
                            yolo_frame, yolo_detection
                        )
                        
                        if face_data and face_data.get('embedding'):
                            embedding_size = len(face_data.get('embedding', []))
                            embedding = face_data.get('embedding')
                            
                            # Tester immédiatement la reconnaissance pour diagnostiquer
                            face_recognition_service.load_encodings()
                            test_person, test_score = face_recognition_service.recognize_face(embedding)
                            logger.info(f"✅ Visage extrait avec InsightFace ({embedding_size}D embedding)")
                            logger.info(f"   Test reconnaissance immédiat: person={test_person.name if test_person else None}, score={test_score:.4f}, threshold={self.business_rules.face_recognition_threshold:.4f}")
                            
                            # Ajouter les résultats du test à face_data
                            if 'test_recognition' not in face_data:
                                face_data['test_recognition'] = {}
                            face_data['test_recognition'] = {
                                'person': test_person.name if test_person else None,
                                'score': test_score
                            }
                        else:
                            logger.warning("⚠️ InsightFace: Aucun visage détecté")
                            face_data = {'face_detected': False, 'method': 'insightface'}
                    except Exception as e:
                        error_msg = f"Erreur InsightFace: {str(e)}"
                        logger.error(f"❌ {error_msg}")
                        extraction_errors.append(error_msg)
                        face_data = None
                
                # Fallback vers MTCNN/FaceDetector si InsightFace a échoué
                if (face_data is None or not face_data.get('face_detected')) and self.business_rules.face_detector:
                    try:
                        logger.info("🔄 Tentative fallback avec MTCNN/FaceDetector...")
                        # Extraire le visage de la détection YOLO
                        face_image = self.business_rules.face_detector.extract_face_from_yolo(
                            yolo_frame, yolo_detection
                        )
                        
                        if face_image is not None:
                            # Générer l'embedding facial
                            embedding = self.business_rules.face_detector.get_face_embedding(face_image)
                            
                            if embedding is not None:
                                # Tester immédiatement la reconnaissance pour diagnostiquer
                                face_recognition_service.load_encodings()
                                test_person, test_score = face_recognition_service.recognize_face(embedding)
                                logger.info(f"✅ Visage extrait avec MTCNN/FaceDetector (fallback)")
                                logger.info(f"   Test reconnaissance immédiat: person={test_person.name if test_person else None}, score={test_score:.4f}, threshold={self.business_rules.face_recognition_threshold:.4f}")
                                
                                face_data = {
                                    'image': face_image,
                                    'embedding': embedding,
                                    'face_detected': True,
                                    'method': 'mtcnn',
                                    'test_recognition': {
                                        'person': test_person.name if test_person else None,
                                        'score': test_score
                                    }
                                }
                            else:
                                logger.warning("⚠️ MTCNN: Visage extrait mais embedding non généré")
                                face_data = {'face_detected': False, 'method': 'mtcnn', 'error': 'no_embedding'}
                        else:
                            logger.warning("⚠️ MTCNN: Aucun visage détecté dans la bounding box")
                            face_data = {'face_detected': False, 'method': 'mtcnn', 'error': 'no_face'}
                    except Exception as e:
                        error_msg = f"Erreur MTCNN: {str(e)}"
                        logger.error(f"❌ {error_msg}")
                        extraction_errors.append(error_msg)
                        if face_data is None:
                            face_data = {'face_detected': False, 'method': 'mtcnn', 'error': str(e)}
                
                # Si aucun service disponible
                if face_data is None:
                    logger.warning("⚠️ Aucun service de reconnaissance faciale disponible")
                    face_data = {
                        'face_detected': False,
                        'method': 'none',
                        'error': 'no_service_available',
                        'extraction_errors': extraction_errors
                    }
                    
            except Exception as e:
                logger.error(f"❌ Erreur critique extraction visage: {e}", exc_info=True)
                face_data = {
                    'face_detected': False,
                    'method': 'error',
                    'error': str(e),
                    'extraction_errors': extraction_errors
                }
        
        # Détecter la zone automatiquement
        zone_type = camera.get_zone_type()
        logger.info(f"=== TRAITEMENT DÉTECTION ===")
        logger.info(f"Caméra: {camera.name}")
        logger.info(f"Location: {camera.location}")
        logger.info(f"Zone détectée: {zone_type}")
        logger.info(f"Heure: {timestamp.hour if timestamp else 'N/A'}h")
        logger.info(f"Confiance: {confidence:.1%}")
        
        # Route vers le bon traitement avec face_data
        # PRIORITÉ: Zone privée doit toujours utiliser sa logique spécifique
        if camera.is_private_zone():
            logger.info("🔒 Utilisation logique ZONE PRIVÉE")
            interpretation = self._interpret_private_zone(yolo_detection, camera, timestamp, face_data)
        
        elif camera.is_main_zone():
            logger.info("🏢 Utilisation logique ZONE PRINCIPALE")
            interpretation = self._interpret_main_zone(yolo_detection, camera, timestamp)
        
        else:
            logger.warning(f"Zone inconnue pour caméra {camera.name}, vérification par location...")
            # Vérifier par location si is_private_zone() a échoué
            if 'priv' in (camera.location or '').lower():
                logger.info("🔒 Zone privée détectée par location, utilisation logique ZONE PRIVÉE")
                interpretation = self._interpret_private_zone(yolo_detection, camera, timestamp, face_data)
            else:
                logger.warning("Utilisation zone principale par défaut")
                interpretation = self._interpret_main_zone(yolo_detection, camera, timestamp)
        
        # Créer incident si valide
        if interpretation:
            logger.info(f"🔍 Validation de l'interprétation: {interpretation.get('type')}")
            is_valid = self._validate_interpretation(interpretation)
            logger.info(f"   Résultat validation: {is_valid}")
            
            if is_valid:
                # Vérifier le délai minimum entre incidents pour cette caméra
                import time
                camera_id = camera.id if camera else 0
                current_time = time.time()
                last_time = self.last_incident_time.get(camera_id, 0)
                time_since_last = current_time - last_time
                
                if time_since_last < self.min_incident_interval:
                    logger.info(f"⏸️ Délai minimum non atteint: {time_since_last:.1f}s < {self.min_incident_interval}s (caméra {camera_id})")
                    logger.info(f"   Incident ignoré pour éviter l'enchaînement")
                    return None
                
                incident_data = self._create_intelligent_incident(interpretation, camera, timestamp)
                
                # Mettre à jour le timestamp du dernier incident pour cette caméra
                if incident_data:
                    self.last_incident_time[camera_id] = current_time
                    logger.info(f"✅ Délai respecté: {time_since_last:.1f}s depuis le dernier incident")
                
                # Déclencher captures si incident créé
                if incident_data and yolo_frame is not None:
                    try:
                        self._trigger_automatic_capture(incident_data, camera, yolo_detection, yolo_frame)
                    except Exception as e:
                        logger.warning(f"Erreur capture: {e}")
                
                return incident_data
            else:
                logger.warning(f"❌ Interprétation rejetée par la validation")
        else:
            logger.info("ℹ️ Aucune interprétation à valider (accès autorisé ou pas d'incident)")
        
        return None
    
    def _interpret_main_zone(self, detection, camera, timestamp):
        """
        ZONE PRINCIPALE : Logique existante
        - Heures critiques (configurables via SystemConfig) = intrusion
        - Par défaut: 22h-6h, mais peut être modifié dynamiquement
        """
        # Utiliser temps simulé si disponible
        if hasattr(self, 'time_simulator') and self.time_simulator is not None:
            if hasattr(self.time_simulator, 'simulation_time') and self.time_simulator.simulation_time is not None:
                timestamp = self.time_simulator.simulation_time
        
        confidence = float(detection.get('confidence', 0))
        current_hour = timestamp.hour
        
        logger.info(f"🏢 Zone Principale - Analyse:")
        logger.info(f"  - Heure: {current_hour}h")
        logger.info(f"  - Confiance: {confidence:.1%}")
        logger.info(f"  - Seuil minimum: {self.business_rules.min_confidence:.1%}")
        
        # Vérifier heures critiques
        is_restricted = self.business_rules.is_restricted_time(timestamp, camera)
        logger.info(f"  - Heures restreintes: {is_restricted}")
        
        if is_restricted and confidence >= self.business_rules.min_confidence:
            # Récupérer les heures configurées pour l'affichage
            hours = self.business_rules.get_zone_hours(camera)
            hours_str = f"{hours['start']}h-{hours['end']}h"
            
            logger.info(f"🚨 INTRUSION Zone Principale détectée")
            logger.info(f"  - Heure: {current_hour}h ({hours_str} = critique)")
            logger.info(f"  - Confiance: {confidence:.1%} >= {self.business_rules.min_confidence:.1%}")
            
            interpretation = {
                'type': 'INTRUSION_NOCTURNE',
                'reason': f"Personne détectée en zone principale pendant heures critiques ({current_hour}h)",
                'severity': 'HIGH',
                'confidence': confidence,
                'zone': 'principale'
            }
            logger.info(f"📋 Interprétation créée: {interpretation.get('type')}")
            return interpretation
        else:
            if not is_restricted:
                logger.info(f"ℹ️ Zone Principale: Heures normales ({current_hour}h), pas d'incident")
            else:
                logger.info(f"⚠️ Zone Principale: Heures critiques mais confiance insuffisante ({confidence:.1%} < {self.business_rules.min_confidence:.1%})")
        
        return None
    
    def _interpret_private_zone(self, detection, camera, timestamp, face_data=None):
        """
        Zone privée avec vraie reconnaissance faciale
        """
        # Utiliser temps simulé si disponible
        if hasattr(self, 'time_simulator') and self.time_simulator is not None:
            if hasattr(self.time_simulator, 'simulation_time') and self.time_simulator.simulation_time is not None:
                timestamp = self.time_simulator.simulation_time
        
        confidence = float(detection.get('confidence', 0))
        current_hour = timestamp.hour
        
        # 1. Vérifier si heures autorisées (8h-18h)
        is_restricted_time = self.business_rules.is_restricted_time(timestamp, camera)
        
        # 2. Vérification faciale réelle
        is_authorized = False
        person_info = None
        recognition_score = 0.0
        face_detected = face_data is not None and face_data.get('face_detected', False)
        recognition_error = None
        
        if face_data is not None and face_data.get('embedding'):
            try:
                is_authorized, person_info = self.business_rules.is_person_authorized(face_data, camera)
                recognition_score = person_info.get('confidence', 0.0) if person_info else 0.0
                logger.info(f"Reconnaissance faciale: Autorisé={is_authorized}, Score={recognition_score:.3f}")
                
                if person_info:
                    logger.info(f"Personne identifiée: {person_info.get('name')}")
            except Exception as e:
                recognition_error = str(e)
                logger.error(f"❌ Erreur lors de la reconnaissance faciale: {e}")
                # En cas d'erreur, considérer comme non autorisé
                is_authorized = False
                person_info = None
        else:
            if face_data and face_data.get('error'):
                recognition_error = face_data.get('error')
            logger.info(f"Pas de donnée faciale disponible (face_detected={face_detected})")
        
        logger.info(f"Zone Privée - Analyse:")
        logger.info(f"  - Heure: {current_hour}h (8h-18h = autorisé)")
        logger.info(f"  - Heures restreintes: {is_restricted_time}")
        logger.info(f"  - Personne autorisée: {is_authorized}")
        logger.info(f"  - Visage détecté: {face_detected}")
        if person_info:
            logger.info(f"  - Personne identifiée: {person_info.get('name', 'N/A')} (score: {recognition_score:.3f})")
        
        # Enregistrer la tentative d'accès
        access_result = 'authorized' if is_authorized else ('no_face' if not face_detected else 'unauthorized')
        incident_type = 'none'
        interpretation = None
        
        # Logique de décision mise à jour
        if not is_restricted_time and is_authorized:
            # Heures autorisées + personne reconnue = OK
            person_name = person_info.get('name', 'Personne reconnue') if person_info else 'Personne reconnue'
            logger.info(f"✅ Accès autorisé pour {person_name}")
            interpretation = None
            incident_type = 'none'
        
        elif not is_restricted_time and not is_authorized:
            # Heures autorisées + personne non reconnue
            reason = "Personne non reconnue" if not face_detected else "Personne non autorisée"
            if person_info:
                reason = f"Personne non autorisée: {person_info.get('name')}"
            
            logger.info(f"🚨 INTRUSION_ZONE_PRIVEE: {reason} pendant heures d'accès")
            
            interpretation = {
                'type': 'INTRUSION_ZONE_PRIVEE',
                'reason': f"{reason} pendant heures d'accès ({current_hour}h)",
                'severity': 'HIGH',
                'confidence': confidence,
                'zone': 'privée',
                'authorized': False,
                'person_info': person_info
            }
            incident_type = 'intrusion_zone_privee'
        
        elif is_restricted_time and is_authorized:
            # Hors 8h-18h + personne autorisée = ACCÈS HORS HEURES
            person_name = person_info.get('name', 'Personne autorisée') if person_info else 'Personne autorisée'
            logger.info(f"⚠️ ACCÈS HORS HEURES: {person_name} hors plage")
            
            interpretation = {
                'type': 'ACCES_HORS_HEURES',
                'reason': f"Personne autorisée ({person_name}) en zone privée hors heures ({current_hour}h)",
                'severity': 'MEDIUM',
                'confidence': confidence,
                'zone': 'privée',
                'authorized': True,
                'person_info': person_info
            }
            incident_type = 'acces_hors_heures'
        
        else:  # is_restricted_time and not is_authorized
            # Hors 8h-18h + personne non autorisée = INTRUSION CRITIQUE
            reason = "Personne non reconnue" if not face_detected else "Personne non autorisée"
            if person_info:
                reason = f"Personne non autorisée: {person_info.get('name')}"
            
            logger.info(f"🚨 INTRUSION CRITIQUE: {reason} hors heures")
            
            interpretation = {
                'type': 'INTRUSION_CRITIQUE',
                'reason': f"{reason} en zone privée hors heures ({current_hour}h)",
                'severity': 'CRITICAL',
                'confidence': confidence,
                'zone': 'privée',
                'authorized': False,
                'person_info': person_info
            }
            incident_type = 'intrusion_critique'
        
        # Log pour déboguer
        if interpretation:
            logger.info(f"📋 Interprétation créée: {interpretation.get('type')} (sévérité: {interpretation.get('severity')})")
        else:
            logger.info("ℹ️ Aucune interprétation créée (accès autorisé)")
        
        # Enregistrer la tentative d'accès dans la base de données
        try:
            from cameras.models import AccessAttempt, AuthorizedPerson
            from django.utils import timezone
            
            person_obj = None
            if person_info and person_info.get('id'):
                try:
                    person_obj = AuthorizedPerson.objects.get(id=person_info['id'])
                except AuthorizedPerson.DoesNotExist:
                    pass
            
            metadata = {
                'confidence': confidence,
                'is_restricted_time': is_restricted_time
            }
            
            if face_data:
                if face_data.get('embedding'):
                    metadata['embedding_size'] = len(face_data.get('embedding', []))
                if face_data.get('method'):
                    metadata['extraction_method'] = face_data.get('method')
                if face_data.get('error'):
                    metadata['extraction_error'] = face_data.get('error')
                if face_data.get('extraction_errors'):
                    metadata['extraction_errors'] = face_data.get('extraction_errors')
            
            if recognition_error:
                metadata['recognition_error'] = recognition_error
            
            # PROBLÈME: AccessAttempt utilise cameras.models.Camera mais nous avons api.models.Camera
            # Solution: Chercher la caméra correspondante dans cameras.models
            from cameras.models import Camera as CamerasCamera
            cameras_camera = None
            try:
                cameras_camera = CamerasCamera.objects.filter(name=camera.name).first()
                if not cameras_camera:
                    logger.debug(f"Caméra {camera.name} non trouvée dans cameras.models pour AccessAttempt")
                    raise ValueError("Caméra non trouvée")
            except Exception as e:
                logger.debug(f"Impossible de mapper caméra pour AccessAttempt: {e}")
                cameras_camera = None
            
            if cameras_camera:
                access_attempt = AccessAttempt.objects.create(
                    camera=cameras_camera,  # Utiliser cameras.models.Camera
                    person=person_obj,
                    access_result=access_result if not recognition_error else 'error',
                    recognition_score=recognition_score if recognition_score > 0 else None,
                    face_detected=face_detected,
                    incident_type=incident_type,
                    hour=current_hour,
                    zone_type=cameras_camera.get_zone_type() if hasattr(cameras_camera, 'get_zone_type') else 'inconnue',
                    metadata=metadata
                )
                logger.info(f"📝 Tentative d'accès enregistrée: ID {access_attempt.id}")
            else:
                logger.debug("AccessAttempt non créé: caméra non mappée entre api.models et cameras.models")
                access_attempt = None
            
        except Exception as e:
            logger.error(f"Erreur enregistrement tentative d'accès: {e}")
        
        return interpretation
    
    def _validate_interpretation(self, interpretation: Dict) -> bool:
        """Valide l'interprétation selon le type d'incident"""
        incident_type = interpretation.get('type', '')
        confidence = float(interpretation.get('confidence', 0))
        zone = interpretation.get('zone', '')
        
        # Seuils de confiance selon le type
        thresholds = {
            'INTRUSION_CRITIQUE': 0.5,      # 50% pour intrusions critiques
            'INTRUSION_NOCTURNE': 0.6,       # 60% pour intrusions nocturnes
            'INTRUSION_ZONE_PRIVEE': 0.6,    # 60% pour intrusions zone privée
            'ACCES_HORS_HEURES': 0.4         # 40% pour accès hors heures
        }
        
        min_confidence = thresholds.get(incident_type, 0.6)
        is_valid = confidence >= min_confidence
        
        logger.info(f"Validation: {incident_type} - Confiance {confidence:.1%} >= {min_confidence:.1%} = {is_valid}")
        
        return is_valid
    
    def _create_intelligent_incident(self, interpretation: Dict, camera: Camera, timestamp: datetime) -> Optional[Dict]:
        """
        Crée un incident intelligent dans la base de données
        """
        try:
            from django.utils import timezone
            from api.models import Incident
            
            incident_type = interpretation.get('type', 'UNKNOWN')
            severity = interpretation.get('severity', 'MEDIUM')
            reason = interpretation.get('reason', 'Incident détecté')
            confidence = interpretation.get('confidence', 0.5)
            zone = interpretation.get('zone', 'inconnue')
            
            # Mapping sévérité vers valeurs DB
            severity_mapping = {
                'LOW': 'low',
                'MEDIUM': 'medium',
                'HIGH': 'high',
                'CRITICAL': 'critical'
            }
            severity_db = severity_mapping.get(severity, 'medium')
            
            logger.info(f"Création incident:")
            logger.info(f"  - Caméra: {camera.name}")
            logger.info(f"  - Zone: {camera.location}")
            logger.info(f"  - Type: {incident_type}")
            logger.info(f"  - Sévérité: {severity_db}")
            
            # Mapper les types d'incident vers les types du modèle
            incident_type_map = {
                'INTRUSION_NOCTURNE': 'intrusion',
                'INTRUSION_ZONE_PRIVEE': 'intrusion',
                'INTRUSION_CRITIQUE': 'intrusion',
                'ACCES_HORS_HEURES': 'intrusion',
                'RECONNAISSANCE_REUSSIE': 'motion',
                'UNKNOWN': 'other'
            }
            
            db_incident_type = incident_type_map.get(incident_type, 'intrusion')
            
            # Créer l'incident dans la base de données
            incident = Incident.objects.create(
                camera=camera,
                incident_type=db_incident_type,
                description=reason,
                severity=severity_db,
                timestamp=timezone.now(),
                status='detected'
            )
            
            logger.info(f"✅ Incident créé dans la base: ID {incident.id}")
            
            # Mettre à jour la tentative d'accès avec l'incident créé
            try:
                from cameras.models import AccessAttempt, Camera as CamerasCamera
                from datetime import timedelta
                # Chercher la caméra correspondante dans cameras.models
                cameras_camera = CamerasCamera.objects.filter(name=camera.name).first()
                if cameras_camera:
                    # Récupérer la dernière tentative d'accès pour cette caméra
                    access_attempt = AccessAttempt.objects.filter(
                        camera=cameras_camera,  # Utiliser cameras.models.Camera
                        timestamp__gte=timezone.now() - timedelta(seconds=10)
                    ).order_by('-timestamp').first()
                else:
                    access_attempt = None
                    logger.debug(f"Caméra {camera.name} non trouvée dans cameras.models pour liaison AccessAttempt")
                
                if access_attempt:
                    access_attempt.incident = incident
                    access_attempt.save()
                    logger.info(f"📝 Tentative d'accès #{access_attempt.id} liée à l'incident #{incident.id}")
            except Exception as e:
                logger.warning(f"Erreur liaison tentative d'accès: {e}")
            
            # Envoyer une notification email en arrière-plan
            try:
                from api.email_notifier import trigger_email_notification
                trigger_email_notification(incident.id)
                logger.info(f"📧 Notification email programmée pour incident {incident.id}")
            except ImportError:
                logger.warning("Module email_notifier non disponible")
            except Exception as e:
                logger.error(f"Erreur programmation notification email: {e}")
            
            # Retourner les données de l'incident
            incident_data = {
                'id': incident.id,
                'camera': camera,
                'incident_type': incident_type,
                'severity': severity_db,
                'description': reason,
                'confidence': confidence,
                'zone': zone,
                'timestamp': timestamp
            }
            
            return incident_data
            
        except ImportError:
            logger.warning("Modèle Incident non disponible, retour des données seulement")
            # Fallback si le modèle n'est pas disponible
            incident_data = {
                'camera': camera,
                'incident_type': interpretation.get('type', 'UNKNOWN'),
                'severity': severity_mapping.get(severity, 'medium'),
                'description': reason,
                'confidence': confidence,
                'zone': zone,
                'timestamp': timestamp
            }
            return incident_data
        except Exception as e:
            logger.error(f"Erreur création incident: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return None
    
    def _trigger_automatic_capture(self, incident_data: Dict, camera: Camera, yolo_detection: Dict, yolo_frame):
        """
        Déclenche une capture automatique lors d'un incident
        Crée 5 captures séquentielles avec le frame YOLO
        """
        try:
            incident_id = incident_data.get('id')
            if not incident_id:
                logger.warning("Pas d'ID incident pour la capture")
                return
            
            # Importer le service de capture
            from api.capture_service import capture_service
            
            logger.info(f"📸 Déclenchement capture automatique pour incident {incident_id}")
            
            # Utiliser le frame YOLO fourni pour créer les captures
            # Le service de capture va créer 5 captures à partir de ce frame
            captures = capture_service.capture_incident_sequence(
                incident_id=incident_id,
                video_source=yolo_frame,  # Passer le frame numpy directement
                num_captures=5,
                interval_seconds=0.1
            )
            
            if captures:
                logger.info(f"✅ {len(captures)} capture(s) créée(s) pour incident {incident_id}")
            else:
                logger.warning(f"⚠️ Aucune capture créée pour incident {incident_id}")
                
        except Exception as e:
            logger.error(f"Erreur lors de la capture automatique: {e}", exc_info=True)
        # À implémenter selon votre système de capture
        logger.info(f"Capture automatique déclenchée pour incident {incident_data.get('incident_type')}")


# Instance globale
security_intelligence_engine = SecurityIntelligenceEngine()

