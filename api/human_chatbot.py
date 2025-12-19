"""
Chatbot conversationnel avec compréhension naturelle du langage
"""
import logging
import re
from typing import Dict, List, Optional, Any
from django.utils import timezone
from django.db.models import Count, Q
from datetime import timedelta

logger = logging.getLogger(__name__)

# Import optionnel de Gemini
try:
    from .gemini_chatbot import GeminiSecurityChatbot
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    GeminiSecurityChatbot = None


class HumanChatbot:
    """
    Chatbot qui comprend le langage naturel et répond de manière conversationnelle
    """
    
    def __init__(self):
        """Initialise le chatbot"""
        self.gemini_chatbot = None
        if GEMINI_AVAILABLE:
            try:
                self.gemini_chatbot = GeminiSecurityChatbot()
            except Exception as e:
                logger.warning(f"Gemini chatbot non disponible: {e}")
        
        # Patterns de compréhension naturelle
        self.intent_patterns = {
            'recent_summary': [
                r'quoi de neuf',
                r'nouveau',
                r'récent',
                r'derniers?',
                r'dernières?',
                r'nouveautés?',
                r'nouveaux?',
                r'nouvelle',
                r'actualité',
                r'actualités',
            ],
            'status': [
                r'ça va',
                r'tout va bien',
                r'statut',
                r'état',
                r'situation',
                r'comment ça va',
                r'état du système',
                r'statut du système',
            ],
            'alerts': [
                r'alertes?',
                r'alerte',
                r'alert',
                r'problème',
                r'problèmes',
                r'incident',
                r'incidents',
            ],
            'detections': [
                r'détection',
                r'détections',
                r'détecté',
                r'vu',
                r'objet',
                r'objets',
                r'personne',
                r'personnes',
            ],
            'cameras': [
                r'caméra',
                r'caméras',
                r'camera',
                r'cameras',
            ],
            'help': [
                r'aide',
                r'help',
                r'commande',
                r'commandes',
                r'que peux',
                r'peux tu',
                r'peut tu',
            ],
        }
    
    def understand_intent(self, natural_message: str) -> Dict[str, Any]:
        """
        Comprend l'intention derrière un message naturel
        
        Args:
            natural_message: Message de l'utilisateur en langage naturel
            
        Returns:
            Dictionnaire avec intent, confidence, entities
        """
        message_lower = natural_message.lower().strip()
        
        # Détecter l'intention principale
        detected_intents = []
        for intent, patterns in self.intent_patterns.items():
            for pattern in patterns:
                if re.search(pattern, message_lower, re.IGNORECASE):
                    detected_intents.append(intent)
                    break
        
        # Intent principal (le premier détecté ou le plus fréquent)
        primary_intent = detected_intents[0] if detected_intents else 'general'
        
        # Extraire les entités (nombres, types d'objets, etc.)
        entities = self._extract_entities(natural_message)
        
        return {
            'intent': primary_intent,
            'confidence': 0.8 if detected_intents else 0.3,
            'all_intents': detected_intents,
            'entities': entities,
            'original_message': natural_message
        }
    
    def _extract_entities(self, message: str) -> Dict[str, Any]:
        """Extrait les entités du message (nombres, types, etc.)"""
        entities = {}
        
        # Extraire les nombres
        numbers = re.findall(r'\d+', message)
        if numbers:
            entities['numbers'] = [int(n) for n in numbers]
        
        # Extraire les types d'objets
        object_types = ['personne', 'voiture', 'sac', 'camion', 'bus', 'moto', 'vélo']
        detected_types = []
        for obj_type in object_types:
            if obj_type in message.lower():
                detected_types.append(obj_type)
        if detected_types:
            entities['object_types'] = detected_types
        
        # Extraire les périodes de temps
        time_patterns = {
            'heure': r'(\d+)\s*(?:heure|h)',
            'minute': r'(\d+)\s*(?:minute|min)',
            'jour': r'(\d+)\s*(?:jour|j)',
        }
        for period, pattern in time_patterns.items():
            match = re.search(pattern, message.lower())
            if match:
                entities[period] = int(match.group(1))
        
        return entities
    
    def chat(self, user_message: str, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Répond à un message utilisateur de manière naturelle
        
        Args:
            user_message: Message de l'utilisateur
            user_id: ID de l'utilisateur (optionnel)
            
        Returns:
            Réponse du chatbot
        """
        # Comprendre l'intention
        intent_data = self.understand_intent(user_message)
        intent = intent_data['intent']
        
        # Répondre selon l'intention
        if intent == 'recent_summary':
            return self._handle_recent_summary(intent_data, user_id)
        elif intent == 'status':
            return self._handle_status(intent_data, user_id)
        elif intent == 'alerts':
            return self._handle_alerts(intent_data, user_id)
        elif intent == 'detections':
            return self._handle_detections(intent_data, user_id)
        elif intent == 'cameras':
            return self._handle_cameras(intent_data, user_id)
        elif intent == 'help':
            return self._handle_help(intent_data, user_id)
        else:
            # Utiliser Gemini si disponible pour les questions générales
            if self.gemini_chatbot:
                return self.gemini_chatbot.chat_with_system_context(
                    user_message=user_message,
                    user_id=user_id,
                    include_recent_detections=True
                )
            else:
                return {
                    "response": "Je ne comprends pas votre demande. Essayez: 'Quoi de neuf ?', 'Ça va ?', 'Montre les alertes', etc.",
                    "intent": "general",
                    "timestamp": timezone.now().isoformat()
                }
    
    def _handle_recent_summary(self, intent_data: Dict, user_id: Optional[int]) -> Dict[str, Any]:
        """Gère les demandes de résumé récent"""
        try:
            from .models import Incident, AIDetection, Camera, Alert
            
            # Dernières 24 heures par défaut
            hours = intent_data['entities'].get('heure', 24)
            since = timezone.now() - timedelta(hours=hours)
            
            # Incidents récents
            recent_incidents = Incident.objects.filter(
                timestamp__gte=since
            ).order_by('-timestamp')[:10]
            
            # Détections récentes
            recent_detections = AIDetection.objects.filter(
                timestamp__gte=since
            ).order_by('-timestamp')[:20]
            
            # Alertes actives
            active_alerts = Alert.objects.filter(
                incident__is_resolved=False
            ).count()
            
            # Construire la réponse
            response_parts = []
            response_parts.append(f"📊 **Résumé des dernières {hours}h :**\n\n")
            
            if recent_incidents.exists():
                response_parts.append(f"🚨 **Incidents:** {recent_incidents.count()} incidents détectés\n")
                for incident in recent_incidents[:5]:
                    response_parts.append(f"  • {incident.get_incident_type_display()} sur {incident.camera.name} à {incident.timestamp.strftime('%H:%M')}\n")
            else:
                response_parts.append("✅ **Incidents:** Aucun incident récent\n")
            
            if recent_detections.exists():
                # Grouper par type
                by_type = recent_detections.values('detection_type').annotate(
                    count=Count('id')
                ).order_by('-count')[:5]
                
                response_parts.append(f"\n🎯 **Détections:** {recent_detections.count()} détections\n")
                for item in by_type:
                    det_type = item['detection_type'] or 'inconnu'
                    count = item['count']
                    response_parts.append(f"  • {det_type}: {count} détection(s)\n")
            else:
                response_parts.append("\n🎯 **Détections:** Aucune détection récente\n")
            
            if active_alerts > 0:
                response_parts.append(f"\n⚠️ **Alertes actives:** {active_alerts} alerte(s) non résolue(s)\n")
            else:
                response_parts.append("\n✅ **Alertes:** Aucune alerte active\n")
            
            return {
                "response": "".join(response_parts),
                "intent": "recent_summary",
                "data": {
                    "incidents_count": recent_incidents.count(),
                    "detections_count": recent_detections.count(),
                    "active_alerts": active_alerts,
                    "period_hours": hours
                },
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur résumé récent: {e}")
            return {
                "response": f"Désolé, une erreur s'est produite: {str(e)}",
                "intent": "recent_summary",
                "error": str(e),
                "timestamp": timezone.now().isoformat()
            }
    
    def _handle_status(self, intent_data: Dict, user_id: Optional[int]) -> Dict[str, Any]:
        """Gère les demandes de statut système"""
        try:
            from .models import Camera, Incident, Alert
            
            total_cameras = Camera.objects.count()
            cameras_online = Camera.objects.filter(status='active').count()
            cameras_offline = total_cameras - cameras_online
            
            active_incidents = Incident.objects.filter(is_resolved=False).count()
            active_alerts = Alert.objects.filter(incident__is_resolved=False).count()
            
            # Dernière heure
            last_hour = timezone.now() - timedelta(hours=1)
            recent_incidents = Incident.objects.filter(timestamp__gte=last_hour).count()
            
            # Construire la réponse
            status_emoji = "✅" if active_incidents == 0 and cameras_offline == 0 else "⚠️"
            
            response = f"""{status_emoji} **Statut du système SECURIVISION:**

📹 **Caméras:** {cameras_online}/{total_cameras} en ligne ({cameras_offline} hors ligne)
🚨 **Incidents actifs:** {active_incidents}
⚠️ **Alertes actives:** {active_alerts}
📊 **Incidents dernière heure:** {recent_incidents}

"""
            
            if active_incidents == 0 and cameras_offline == 0:
                response += "✅ Tout fonctionne normalement !"
            elif active_incidents > 0:
                response += f"⚠️ {active_incidents} incident(s) nécessitent votre attention."
            elif cameras_offline > 0:
                response += f"⚠️ {cameras_offline} caméra(s) hors ligne."
            
            return {
                "response": response,
                "intent": "status",
                "data": {
                    "cameras_online": cameras_online,
                    "cameras_total": total_cameras,
                    "active_incidents": active_incidents,
                    "active_alerts": active_alerts,
                    "recent_incidents": recent_incidents
                },
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur statut: {e}")
            return {
                "response": f"Désolé, une erreur s'est produite: {str(e)}",
                "intent": "status",
                "error": str(e),
                "timestamp": timezone.now().isoformat()
            }
    
    def _handle_alerts(self, intent_data: Dict, user_id: Optional[int]) -> Dict[str, Any]:
        """Gère les demandes d'alertes"""
        try:
            from .models import Alert
            
            # Alertes actives
            active_alerts = Alert.objects.filter(
                incident__is_resolved=False
            ).order_by('-created_at')[:10]
            
            if active_alerts.exists():
                response_parts = [f"⚠️ **Alertes actives ({active_alerts.count()}):**\n\n"]
                for alert in active_alerts:
                    level_emoji = {
                        'critical': '🔴',
                        'high': '🟠',
                        'medium': '🟡',
                        'low': '🟢'
                    }.get(alert.alert_level, '⚪')
                    
                    response_parts.append(
                        f"{level_emoji} **{alert.get_alert_level_display().upper()}** - {alert.incident.camera.name}\n"
                        f"   {alert.message}\n"
                        f"   {alert.created_at.strftime('%d/%m/%Y %H:%M')}\n\n"
                    )
            else:
                response_parts = ["✅ **Aucune alerte active** - Tout est calme !"]
            
            return {
                "response": "".join(response_parts),
                "intent": "alerts",
                "data": {
                    "alerts_count": active_alerts.count(),
                    "alerts": [
                        {
                            "id": a.id,
                            "level": a.alert_level,
                            "message": a.message,
                            "camera": a.incident.camera.name,
                            "timestamp": a.created_at.isoformat()
                        }
                        for a in active_alerts
                    ]
                },
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur alertes: {e}")
            return {
                "response": f"Désolé, une erreur s'est produite: {str(e)}",
                "intent": "alerts",
                "error": str(e),
                "timestamp": timezone.now().isoformat()
            }
    
    def _handle_detections(self, intent_data: Dict, user_id: Optional[int]) -> Dict[str, Any]:
        """Gère les demandes de détections"""
        try:
            from .models import AIDetection
            
            # Dernières détections
            limit = intent_data['entities'].get('numbers', [10])[0] if intent_data['entities'].get('numbers') else 10
            recent = AIDetection.objects.all().order_by('-timestamp')[:limit]
            
            if recent.exists():
                response_parts = [f"🎯 **Dernières {recent.count()} détections:**\n\n"]
                for det in recent:
                    response_parts.append(
                        f"• **{det.get_detection_type_display()}** ({det.confidence:.1%}) "
                        f"sur {det.camera.name}\n"
                        f"  {det.timestamp.strftime('%d/%m/%Y %H:%M:%S')}\n\n"
                    )
            else:
                response_parts = ["🎯 **Aucune détection récente**"]
            
            return {
                "response": "".join(response_parts),
                "intent": "detections",
                "data": {
                    "detections_count": recent.count(),
                    "detections": [
                        {
                            "id": d.id,
                            "type": d.detection_type,
                            "confidence": d.confidence,
                            "camera": d.camera.name,
                            "timestamp": d.timestamp.isoformat()
                        }
                        for d in recent
                    ]
                },
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur détections: {e}")
            return {
                "response": f"Désolé, une erreur s'est produite: {str(e)}",
                "intent": "detections",
                "error": str(e),
                "timestamp": timezone.now().isoformat()
            }
    
    def _handle_cameras(self, intent_data: Dict, user_id: Optional[int]) -> Dict[str, Any]:
        """Gère les demandes sur les caméras"""
        try:
            from .models import Camera
            
            cameras = Camera.objects.all()
            
            if cameras.exists():
                response_parts = [f"📹 **Caméras ({cameras.count()}):**\n\n"]
                for cam in cameras:
                    status_emoji = "🟢" if cam.status == 'active' else "🔴"
                    response_parts.append(
                        f"{status_emoji} **{cam.name}** - {cam.location}\n"
                        f"   Statut: {cam.get_status_display()}\n"
                        f"   IP: {cam.ip_address}\n\n"
                    )
            else:
                response_parts = ["📹 **Aucune caméra configurée**"]
            
            return {
                "response": "".join(response_parts),
                "intent": "cameras",
                "data": {
                    "cameras_count": cameras.count(),
                    "cameras": [
                        {
                            "id": c.id,
                            "name": c.name,
                            "location": c.location,
                            "status": c.status,
                            "ip_address": c.ip_address
                        }
                        for c in cameras
                    ]
                },
                "timestamp": timezone.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Erreur caméras: {e}")
            return {
                "response": f"Désolé, une erreur s'est produite: {str(e)}",
                "intent": "cameras",
                "error": str(e),
                "timestamp": timezone.now().isoformat()
            }
    
    def _handle_help(self, intent_data: Dict, user_id: Optional[int]) -> Dict[str, Any]:
        """Gère les demandes d'aide"""
        response = """🤖 **Commandes disponibles:**

**Questions générales:**
• "Quoi de neuf ?" → Résumé des derniers incidents
• "Ça va ?" → Statut global du système
• "Montre les alertes" → Liste des alertes actives
• "Détections récentes" → Dernières détections YOLO
• "Liste les caméras" → État des caméras

**Exemples de phrases naturelles:**
• "Y'a quoi de nouveau ?"
• "Tout va bien au niveau sécurité ?"
• "Montre-moi les alertes"
• "Qu'est-ce qui s'est passé aujourd'hui ?"
• "Combien de caméras sont en ligne ?"

**Questions techniques:**
• Vous pouvez poser des questions sur le système, les détections, etc.
• Le chatbot utilisera Gemini pour répondre aux questions complexes.
"""
        
        return {
            "response": response,
            "intent": "help",
            "timestamp": timezone.now().isoformat()
        }


# Instance globale
human_chatbot = HumanChatbot()



