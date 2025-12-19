"""
Service de chatbot intelligent pour SECURIVISION.
Version améliorée avec support salutations, vidéos et interactions naturelles.
"""
import logging
import re
import random
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Count, Q, Avg, Max
from django.db import models
from .models import Camera, Incident, Alert, AIDetection

logger = logging.getLogger(__name__)


class SecurityChatbot:
    """
    Chatbot intelligent pour répondre aux questions sur le système de surveillance.
    Version améliorée avec interactions naturelles, mémoire conversationnelle et accès complet aux données.
    """
    
    def __init__(self):
        # Mémoire conversationnelle (session)
        self.conversation_memory = {}  # {user_id: [messages]}
        
        # Salutations naturelles améliorées
        self.greeting_patterns = [
            r'^(bonjour|salut|hello|hi|hey|bonsoir|bonne\s+journée|bonne\s+soirée)',
            r'^(ça\s+va|comment\s+ça\s+va|comment\s+allez\s+vous|comment\s+vas\s+tu)',
            r'^(bonjour|salut).*',
            r'^(yo|wesh|hey\s+toi)',
        ]
        
        # Intentions améliorées avec plus de variantes
        self.intent_patterns = {
            'greeting': [
                r'bonjour', r'salut', r'hello', r'hi', r'hey', r'bonsoir',
                r'bonne\s+journée', r'bonne\s+soirée', r'ça\s+va', r'comment\s+ça\s+va'
            ],
            'stats': [
                r'statistiques?', r'stats?', r'compteur', r'nombre', r'combien',
                r'métriques?', r'indicateurs?', r'chiffres?', r'vue\s+d\'ensemble',
                r'résumé', r'aperçu', r'overview'
            ],
            'cameras': [
                r'caméra', r'caméras?', r'camera', r'cameras?', r'vidéo',
                r'streaming', r'flux', r'état.*caméra', r'quelle\s+caméra',
                r'caméra\s+.*\s+fonctionne', r'caméra\s+.*\s+active'
            ],
            'videos': [
                r'vidéo', r'vidéos?', r'video', r'videos?', r'enregistrement',
                r'enregistrements?', r'streaming', r'diffusion', r'flux\s+vidéo',
                r'qualité\s+vidéo', r'résolution', r'fps', r'images\s+par\s+seconde',
                r'visionner', r'voir\s+la\s+vidéo', r'regarder', r'playback'
            ],
            'alerts': [
                r'alerte', r'alertes?', r'warning', r'attention', r'problème',
                r'incident', r'urgent', r'critique', r'critiques?'
            ],
            'incidents': [
                r'incident', r'incidents?', r'événement', r'événements?',
                r'historique', r'historiques?', r'résolu', r'en\s+cours',
                r'ouvert', r'fermé'
            ],
            'detections': [
                r'détection', r'détections?', r'yolo', r'ia', r'intelligence',
                r'personne', r'véhicule', r'objet.*détecté', r'que\s+vois\s+tu',
                r'qu\'est.*ce\s+que.*vois', r'qu\'est.*ce\s+qui\s+est\s+détecté'
            ],
            'status': [
                r'statut', r'état', r'status', r'fonctionne', r'opérationnel',
                r'actif', r'inactif', r'en\s+ligne', r'hors\s+ligne', r'tout\s+va\s+bien',
                r'système\s+.*\s+fonctionne'
            ],
            'help': [
                r'aide', r'help', r'commande', r'commandes?', r'que.*peux',
                r'que.*peut', r'comment', r'que\s+puis.*faire', r'que\s+peux.*faire'
            ],
            'analytics': [
                r'analytics', r'analytique', r'rapport', r'rapports?', r'graphique',
                r'graphiques?', r'évolution', r'tendance', r'tendances?', r'performance',
                r'performances?', r'métrique', r'métriques?'
            ],
            'comparison': [
                r'comparer', r'comparaison', r'comparé', r'différence', r'différences?',
                r'vs', r'versus', r'contre', r'entre'
            ],
            'trends': [
                r'tendance', r'tendances?', r'évolution', r'évolutions?', r'progression',
                r'augmentation', r'diminution', r'hausse', r'baisse'
            ]
        }
        
        # Réponses de salutation variées
        self.greeting_responses = [
            "Bonjour ! 👋 Je suis l'assistant SecuriVision. Comment puis-je vous aider aujourd'hui ?",
            "Salut ! 😊 Je suis là pour répondre à vos questions sur le système de surveillance.",
            "Bonjour ! 🎥 Je peux vous renseigner sur les caméras, alertes, incidents et détections IA.",
            "Hello ! 👋 Que souhaitez-vous savoir sur votre système de surveillance ?",
            "Bonjour ! Je suis votre assistant SecuriVision. Posez-moi vos questions !",
        ]
    
    def process_query(self, user_message: str, user_id: Optional[int] = None, conversation_context: Optional[List] = None) -> Dict:
        """
        Traite une question de l'utilisateur et retourne une réponse.
        Version améliorée avec mémoire conversationnelle et compréhension contextuelle.
        
        Args:
            user_message: Message de l'utilisateur
            user_id: ID de l'utilisateur (pour la mémoire conversationnelle)
            conversation_context: Contexte de la conversation précédente
            
        Returns:
            Dictionnaire avec réponse, type, et données optionnelles
        """
        try:
            user_message_lower = user_message.lower().strip()
            
            # Sauvegarder dans la mémoire conversationnelle
            if user_id:
                if user_id not in self.conversation_memory:
                    self.conversation_memory[user_id] = []
                self.conversation_memory[user_id].append({
                    'role': 'user',
                    'message': user_message,
                    'timestamp': timezone.now()
                })
                # Garder seulement les 10 derniers messages
                if len(self.conversation_memory[user_id]) > 10:
                    self.conversation_memory[user_id] = self.conversation_memory[user_id][-10:]
            
            # Vérifier d'abord les salutations
            if self._is_greeting(user_message_lower):
                response = self._get_greeting_response()
                self._save_to_memory(user_id, response)
                return response
            
            # Détecter l'intention avec contexte
            intent = self._detect_intent_with_context(user_message_lower, conversation_context)
            
            # Générer la réponse selon l'intention
            if intent == 'greeting':
                response = self._get_greeting_response()
            elif intent == 'stats':
                response = self._get_system_stats()
            elif intent == 'cameras':
                response = self._get_camera_info(user_message_lower)
            elif intent == 'videos':
                response = self._get_video_info(user_message_lower)
            elif intent == 'alerts':
                response = self._get_alerts_info(user_message_lower)
            elif intent == 'incidents':
                response = self._get_incidents_info(user_message_lower)
            elif intent == 'detections':
                response = self._get_detections_info(user_message_lower)
            elif intent == 'status':
                response = self._get_system_status()
            elif intent == 'analytics':
                response = self._get_analytics_info(user_message_lower)
            elif intent == 'help':
                response = self._get_help()
            else:
                response = self._get_default_response(user_message_lower)
            
            # Sauvegarder la réponse dans la mémoire
            self._save_to_memory(user_id, response)
            
            return response
            
        except Exception as e:
            logger.exception(f"Erreur dans process_query: {e}")
            return {
                'response': f"❌ Désolé, une erreur s'est produite. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _detect_intent_with_context(self, message: str, context: Optional[List] = None) -> str:
        """Détecte l'intention avec prise en compte du contexte conversationnel."""
        # Détection de base
        intent = self._detect_intent(message)
        
        # Améliorer avec le contexte si disponible
        if context:
            # Chercher des références à des entités mentionnées précédemment
            for prev_msg in context[-3:]:  # 3 derniers messages
                if prev_msg.get('role') == 'user':
                    prev_text = prev_msg.get('message', '').lower()
                    # Si le message précédent mentionnait une caméra, continuer sur ce sujet
                    if 'caméra' in prev_text and ('celle' in message or 'elle' in message or 'même' in message):
                        return 'cameras'
                    # Si le message précédent mentionnait des incidents
                    if 'incident' in prev_text and ('ceux' in message or 'ils' in message or 'elles' in message):
                        return 'incidents'
        
        return intent
    
    def _save_to_memory(self, user_id: Optional[int], response: Dict):
        """Sauvegarde la réponse dans la mémoire conversationnelle."""
        if user_id and user_id in self.conversation_memory:
            self.conversation_memory[user_id].append({
                'role': 'bot',
                'message': response.get('response', ''),
                'type': response.get('type', 'unknown'),
                'timestamp': timezone.now()
            })
    
    def _is_greeting(self, message: str) -> bool:
        """Vérifie si le message est une salutation."""
        for pattern in self.greeting_patterns:
            if re.search(pattern, message, re.IGNORECASE):
                return True
        return False
    
    def _get_greeting_response(self) -> Dict:
        """Retourne une réponse de salutation variée."""
        response = random.choice(self.greeting_responses)
        return {
            'response': response,
            'type': 'greeting',
            'data': {}
        }
    
    def _detect_intent(self, message: str) -> str:
        """Détecte l'intention de l'utilisateur avec scoring amélioré."""
        scores = {}
        
        for intent, patterns in self.intent_patterns.items():
            score = 0
            for pattern in patterns:
                matches = len(re.findall(pattern, message, re.IGNORECASE))
                score += matches * 2  # Poids plus important pour les correspondances
            if score > 0:
                scores[intent] = score
        
        if scores:
            # Retourner l'intention avec le score le plus élevé
            return max(scores, key=scores.get)
        
        return 'unknown'
    
    def _get_system_stats(self) -> Dict:
        """Récupère les statistiques générales du système."""
        try:
            total_cameras = Camera.objects.count()
            active_cameras = Camera.objects.filter(status='active').count()
            
            today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
            incidents_today = Incident.objects.filter(timestamp__gte=today_start).count()
            incidents_pending = Incident.objects.filter(is_resolved=False).count()
            
            active_alerts = Alert.objects.filter(is_acknowledged=False).count()
            
            # Détections dernières 24h
            since_24h = timezone.now() - timedelta(hours=24)
            detections_24h = AIDetection.objects.filter(timestamp__gte=since_24h).count()
            
            # Analyse contextuelle
            status_emoji = "🟢" if active_cameras > 0 and incidents_pending < 3 else "🟡" if active_cameras > 0 else "🔴"
            status_text = "opérationnel" if active_cameras > 0 and incidents_pending < 3 else "attention requise" if active_cameras > 0 else "hors service"
            
            response = (
                f"📊 **Vue d'ensemble SECURIVISION**\n\n"
                f"{status_emoji} **État du système:** {status_text}\n\n"
                f"🎥 **Surveillance:**\n"
                f"   • {active_cameras} caméra(s) active(s) sur {total_cameras} total\n"
                f"   • Taux de disponibilité: {round((active_cameras/total_cameras*100) if total_cameras > 0 else 0, 1)}%\n\n"
                f"⚠️ **Sécurité:**\n"
                f"   • {incidents_today} incident(s) détecté(s) aujourd'hui\n"
                f"   • {incidents_pending} incident(s) en attente de résolution\n"
                f"   • {active_alerts} alerte(s) active(s)\n\n"
                f"🤖 **Intelligence Artificielle:**\n"
                f"   • {detections_24h} détection(s) YOLO dans les dernières 24h"
            )
            
            # Ajouter des recommandations
            if incidents_pending > 5:
                response += f"\n\n⚠️ **Recommandation:** Nombre élevé d'incidents en attente. Vérifiez la page Incidents."
            elif active_cameras == 0:
                response += f"\n\n🔴 **Alerte:** Aucune caméra active. Vérifiez la connexion des caméras."
            elif detections_24h > 100:
                response += f"\n\n📈 **Activité:** Forte activité détectée. Le système fonctionne bien."
            
            return {
                'response': response,
                'type': 'stats',
                'data': {
                    'total_cameras': total_cameras,
                    'active_cameras': active_cameras,
                    'incidents_today': incidents_today,
                    'incidents_pending': incidents_pending,
                    'active_alerts': active_alerts,
                    'detections_24h': detections_24h
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des stats: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des statistiques. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_camera_info(self, message: str) -> Dict:
        """Récupère les informations sur les caméras avec détection améliorée."""
        try:
            cameras = Camera.objects.all()
            active_cameras = cameras.filter(status='active')
            
            # Détecter questions spécifiques
            if any(word in message.lower() for word in ['active', 'actives', 'fonctionne', 'fonctionnent', 'en ligne']):
                return self._get_active_cameras_info(active_cameras, cameras)
            
            # Vérifier si demande spécifique d'une caméra
            camera_name_match = re.search(
                r'caméra\s+([^?]+)|([A-Z0-9]+)\s+usb|usb\s+([A-Z0-9]+)|caméra\s+([A-Za-z0-9\s]+)',
                message, re.IGNORECASE
            )
            if camera_name_match:
                camera_name = (camera_name_match.group(1) or camera_name_match.group(2) or 
                             camera_name_match.group(3) or camera_name_match.group(4))
                if camera_name and camera_name.strip():
                    camera = cameras.filter(name__icontains=camera_name.strip()).first()
                    if camera:
                        return self._get_single_camera_info(camera)
            
            # Détecter si demande USB
            if 'usb' in message.lower():
                usb_cameras = cameras.filter(
                    models.Q(name__icontains='USB') | models.Q(ip_address='127.0.0.1')
                )
                if usb_cameras.exists():
                    response = f"📹 **Caméras USB**\n\n"
                    for cam in usb_cameras:
                        status_emoji = "🟢" if cam.status == 'active' else "🔴"
                        response += f"{status_emoji} **{cam.name}**\n"
                        response += f"   📍 {cam.location}\n"
                        response += f"   🌐 IP: {cam.ip_address}\n"
                        response += f"   ⚡ Statut: {cam.get_status_display()}\n\n"
                    return {
                        'response': response,
                        'type': 'cameras',
                        'data': {'cameras': [{'id': c.id, 'name': c.name} for c in usb_cameras]}
                    }
            
            # Liste toutes les caméras avec plus de détails
            camera_list = []
            for cam in cameras.order_by('name'):
                status_emoji = "🟢" if cam.status == 'active' else "🔴"
                camera_type = "USB" if 'USB' in cam.name or cam.ip_address == '127.0.0.1' else "Réseau"
                camera_list.append(
                    f"{status_emoji} **{cam.name}**\n"
                    f"   📍 {cam.location} • {camera_type}\n"
                    f"   🌐 {cam.ip_address}"
                )
            
            response = (
                f"📹 **Réseau de caméras**\n\n"
                f"**Résumé:** {active_cameras.count()}/{cameras.count()} caméras actives\n\n"
            )
            
            if camera_list:
                response += "\n\n".join(camera_list)
            else:
                response += "Aucune caméra configurée."
            
            return {
                'response': response,
                'type': 'cameras',
                'data': {
                    'total': cameras.count(),
                    'active': active_cameras.count(),
                    'cameras': [
                        {
                            'id': cam.id,
                            'name': cam.name,
                            'location': cam.location,
                            'status': cam.status
                        }
                        for cam in active_cameras
                    ]
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des caméras: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des caméras. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_active_cameras_info(self, active_cameras, all_cameras) -> Dict:
        """Informations détaillées sur les caméras actives."""
        total = all_cameras.count()
        active_count = active_cameras.count()
        inactive_count = total - active_count
        
        usb_active = active_cameras.filter(
            models.Q(name__icontains='USB') | models.Q(ip_address='127.0.0.1')
        ).count()
        network_active = active_cameras.exclude(
            models.Q(name__icontains='USB') | models.Q(ip_address='127.0.0.1')
        ).count()
        
        response = (
            f"📹 **Caméras Actives**\n\n"
            f"**Statut:** {active_count}/{total} caméras actives\n"
            f"   ✅ {active_count} active(s)\n"
            f"   ❌ {inactive_count} inactive(s)\n\n"
        )
        
        if active_count > 0:
            response += f"**Répartition:**\n"
            response += f"   📹 {usb_active} caméra(s) USB\n"
            response += f"   🌐 {network_active} caméra(s) réseau\n\n"
            response += "**Caméras actives:**\n"
            for cam in active_cameras[:10]:
                camera_type = "USB" if 'USB' in cam.name or cam.ip_address == '127.0.0.1' else "Réseau"
                response += f"   🟢 {cam.name} ({camera_type}) - {cam.location}\n"
        else:
            response += "⚠️ **Aucune caméra active actuellement.**\n\n"
            response += "💡 **Actions possibles:**\n"
            response += "   • Vérifiez les connexions des caméras\n"
            response += "   • Activez une caméra depuis la page 'Caméras'\n"
            response += "   • Vérifiez les paramètres réseau"
        
        return {
            'response': response,
            'type': 'cameras_active',
            'data': {
                'total': total,
                'active': active_count,
                'inactive': inactive_count,
                'usb_active': usb_active,
                'network_active': network_active
            }
            }
    
    def _get_single_camera_info(self, camera: Camera) -> Dict:
        """Récupère les informations détaillées d'une caméra spécifique."""
        try:
            # Derniers incidents
            recent_incidents = Incident.objects.filter(camera=camera).order_by('-timestamp')[:5]
            total_incidents = Incident.objects.filter(camera=camera).count()
            unresolved_incidents = Incident.objects.filter(camera=camera, is_resolved=False).count()
            
            # Détections récentes
            since_1h = timezone.now() - timedelta(hours=1)
            since_24h = timezone.now() - timedelta(hours=24)
            recent_detections_1h = AIDetection.objects.filter(
                camera=camera,
                timestamp__gte=since_1h
            ).count()
            recent_detections_24h = AIDetection.objects.filter(
                camera=camera,
                timestamp__gte=since_24h
            ).count()
            
            # Détections par type (24h)
            detections_by_type = AIDetection.objects.filter(
                camera=camera,
                timestamp__gte=since_24h
            ).values('detection_type').annotate(count=Count('id')).order_by('-count')[:5]
            
            # Type de caméra
            camera_type = "USB" if 'USB' in camera.name or camera.ip_address == '127.0.0.1' else "Réseau"
            status_emoji = "🟢" if camera.status == 'active' else "🔴"
            
            response = (
                f"📹 **{camera.name}**\n\n"
                f"{status_emoji} **Statut:** {camera.get_status_display()}\n"
                f"📍 **Localisation:** {camera.location}\n"
                f"🌐 **IP:** {camera.ip_address}\n"
                f"🔌 **Type:** {camera_type}\n\n"
            )
            
            # Détections IA
            if recent_detections_24h > 0:
                response += f"🤖 **Détections IA (24h):** {recent_detections_24h}\n"
                response += f"   • Dernière heure: {recent_detections_1h}\n"
                if detections_by_type:
                    response += f"   • Types détectés:\n"
                    type_emojis = {
                        'person': '👤', 'car': '🚗', 'truck': '🚚', 'bus': '🚌',
                        'motorcycle': '🏍️', 'bicycle': '🚲', 'dog': '🐕', 'cat': '🐱'
                    }
                    for item in detections_by_type:
                        det_type = item['detection_type']
                        emoji = type_emojis.get(det_type, '📦')
                        response += f"     {emoji} {det_type}: {item['count']}\n"
                response += "\n"
            else:
                response += f"🤖 **Détections IA:** Aucune détection récente\n\n"
            
            # Incidents
            if total_incidents > 0:
                response += f"⚠️ **Incidents:**\n"
                response += f"   • Total: {total_incidents}\n"
                response += f"   • En attente: {unresolved_incidents}\n"
                if recent_incidents.exists():
                    response += f"   • Derniers incidents:\n"
                    for inc in recent_incidents[:3]:
                        time_ago = timezone.now() - inc.timestamp
                        if time_ago.total_seconds() < 3600:
                            time_str = f"il y a {int(time_ago.total_seconds()/60)} min"
                        else:
                            time_str = f"il y a {int(time_ago.total_seconds()/3600)}h"
                        status_icon = "✅" if inc.is_resolved else "🔴"
                        response += f"     {status_icon} {inc.get_incident_type_display()} ({time_str})\n"
                response += "\n"
            else:
                response += f"✅ **Incidents:** Aucun incident enregistré\n\n"
            
            # Recommandations
            if camera.status != 'active':
                response += "💡 **Recommandation:** Activez cette caméra pour commencer la surveillance."
            elif recent_detections_24h == 0:
                response += "💡 **Astuce:** Activez YOLO sur cette caméra pour voir les détections en temps réel."
            elif unresolved_incidents > 0:
                response += f"⚠️ **Attention:** {unresolved_incidents} incident(s) en attente de résolution."
            
            return {
                'response': response,
                'type': 'camera_detail',
                'data': {
                    'camera_id': camera.id,
                    'name': camera.name,
                    'location': camera.location,
                    'status': camera.status,
                    'recent_detections_1h': recent_detections_1h,
                    'recent_detections_24h': recent_detections_24h,
                    'total_incidents': total_incidents,
                    'unresolved_incidents': unresolved_incidents
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des infos caméra: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des informations. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_video_info(self, message: str) -> Dict:
        """Récupère les informations sur les vidéos et streaming."""
        try:
            cameras = Camera.objects.all()
            active_cameras = cameras.filter(status='active')
            
            # Détecter questions spécifiques sur vidéos
            if any(word in message.lower() for word in ['qualité', 'résolution', 'fps', 'images par seconde']):
                return self._get_video_quality_info(active_cameras)
            
            if any(word in message.lower() for word in ['enregistrement', 'enregistrements', 'historique vidéo']):
                return self._get_video_recording_info()
            
            if any(word in message.lower() for word in ['streaming', 'diffusion', 'flux']):
                return self._get_streaming_info(active_cameras)
            
            # Réponse générale sur les vidéos
            total_active = active_cameras.count()
            usb_cameras = active_cameras.filter(
                models.Q(name__icontains='USB') | models.Q(ip_address='127.0.0.1')
            )
            network_cameras = active_cameras.exclude(
                models.Q(name__icontains='USB') | models.Q(ip_address='127.0.0.1')
            )
            
            response = (
                f"📹 **Informations Vidéo**\n\n"
                f"**Caméras actives:** {total_active}\n"
                f"   • {usb_cameras.count()} caméra(s) USB\n"
                f"   • {network_cameras.count()} caméra(s) réseau\n\n"
            )
            
            if total_active > 0:
                response += "**Fonctionnalités disponibles:**\n"
                response += "   ✅ Streaming en temps réel\n"
                response += "   ✅ Détection YOLO sur flux vidéo\n"
                response += "   ✅ Capture d'images\n"
                response += "   ✅ Analyse IA en temps réel\n\n"
                response += "💡 **Astuce:** Activez YOLO sur une caméra pour voir les détections en direct !"
            else:
                response += "⚠️ Aucune caméra active. Activez une caméra pour commencer le streaming."
            
            return {
                'response': response,
                'type': 'videos',
                'data': {
                    'total_active': total_active,
                    'usb_count': usb_cameras.count(),
                    'network_count': network_cameras.count()
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des infos vidéo: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des informations vidéo. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_video_quality_info(self, cameras) -> Dict:
        """Informations sur la qualité vidéo."""
        response = (
            "📹 **Qualité Vidéo**\n\n"
            "**Paramètres par défaut:**\n"
            "   • Résolution: Adaptative (selon caméra)\n"
            "   • FPS: 30 images/seconde\n"
            "   • Format: H.264/H.265\n\n"
            "**Caméras actives:**\n"
        )
        
        for cam in cameras[:5]:
            camera_type = "USB" if 'USB' in cam.name or cam.ip_address == '127.0.0.1' else "Réseau"
            response += f"   📹 {cam.name} ({camera_type})\n"
        
        response += "\n💡 La qualité peut varier selon la connexion réseau et le type de caméra."
        
        return {
            'response': response,
            'type': 'video_quality',
            'data': {}
        }
    
    def _get_video_recording_info(self) -> Dict:
        """Informations sur les enregistrements vidéo."""
        response = (
            "📼 **Enregistrements Vidéo**\n\n"
            "**Fonctionnalités:**\n"
            "   • Capture d'images depuis le streaming\n"
            "   • Détections YOLO enregistrées automatiquement\n"
            "   • Historique des incidents avec images\n\n"
            "**Accès:**\n"
            "   • Consultez la page 'Incidents' pour voir les captures\n"
            "   • Les détections IA sont sauvegardées automatiquement\n"
            "   • Utilisez le bouton 'Capture' sur les caméras actives\n\n"
            "💡 Les enregistrements sont liés aux incidents et détections pour faciliter l'analyse."
        )
        
        return {
            'response': response,
            'type': 'video_recording',
            'data': {}
        }
    
    def _get_streaming_info(self, cameras) -> Dict:
        """Informations sur le streaming."""
        total = cameras.count()
        usb_count = cameras.filter(
            models.Q(name__icontains='USB') | models.Q(ip_address='127.0.0.1')
        ).count()
        
        response = (
            f"📡 **Streaming en Temps Réel**\n\n"
            f"**Statut:** {total} caméra(s) en streaming\n"
            f"   • {usb_count} caméra(s) USB (streaming local)\n"
            f"   • {total - usb_count} caméra(s) réseau (streaming IP)\n\n"
        )
        
        if total > 0:
            response += "**Fonctionnalités actives:**\n"
            response += "   ✅ Vision en temps réel\n"
            response += "   ✅ Détection YOLO toutes les 2 secondes\n"
            response += "   ✅ Alertes automatiques\n"
            response += "   ✅ Capture d'images\n\n"
            response += "**Pour activer YOLO:**\n"
            response += "   1. Allez sur la page 'Caméras'\n"
            response += "   2. Cliquez sur le bouton YOLO (icône verte)\n"
            response += "   3. Les détections apparaîtront en temps réel\n"
        else:
            response += "⚠️ Aucune caméra en streaming. Activez une caméra pour commencer."
        
        return {
            'response': response,
            'type': 'streaming',
            'data': {'total': total, 'usb_count': usb_count}
        }
    
    def _get_alerts_info(self, message: str = "") -> Dict:
        """Récupère les informations sur les alertes avec filtrage amélioré."""
        try:
            active_alerts = Alert.objects.filter(is_acknowledged=False).order_by('-created_at')
            
            # Filtrer par niveau si demandé
            if 'critique' in message.lower() or 'critical' in message.lower():
                active_alerts = active_alerts.filter(alert_level='critical')
                filter_text = "critiques"
            elif 'élevé' in message.lower() or 'high' in message.lower():
                active_alerts = active_alerts.filter(alert_level='high')
                filter_text = "élevées"
            elif 'moyen' in message.lower() or 'medium' in message.lower():
                active_alerts = active_alerts.filter(alert_level='medium')
                filter_text = "moyennes"
            elif 'faible' in message.lower() or 'low' in message.lower():
                active_alerts = active_alerts.filter(alert_level='low')
                filter_text = "faibles"
            else:
                filter_text = None
            
            # Par niveau (toujours calculer pour le résumé)
            critical = Alert.objects.filter(is_acknowledged=False, alert_level='critical').count()
            high = Alert.objects.filter(is_acknowledged=False, alert_level='high').count()
            medium = Alert.objects.filter(is_acknowledged=False, alert_level='medium').count()
            low = Alert.objects.filter(is_acknowledged=False, alert_level='low').count()
            total = active_alerts.count()
            
            if total == 0:
                if filter_text:
                    response = f"✅ **Aucune alerte {filter_text} active**\n\nLe système fonctionne normalement."
                else:
                    response = "✅ **Aucune alerte active**\n\nLe système fonctionne normalement, aucune alerte en cours."
            else:
                title = f"🚨 **Alertes {filter_text if filter_text else 'de sécurité'}**\n\n" if filter_text else "🚨 **Alertes de sécurité**\n\n"
                response = (
                    f"{title}"
                    f"**Résumé:** {total} alerte(s) active(s)\n\n"
                )
                
                # Afficher le résumé par niveau seulement si pas de filtre
                if not filter_text:
                    response += (
                    f"**Par niveau:**\n"
                    f"🔴 Critiques: {critical}\n"
                    f"🟠 Élevées: {high}\n"
                    f"🟡 Moyennes: {medium}\n"
                        f"🟢 Faibles: {low}\n\n"
                )
                
                # Dernières alertes avec plus de contexte
                if active_alerts.exists():
                    response += "\n\n**Dernières alertes:**\n"
                    for alert in active_alerts[:5]:
                        level_emoji = {
                            'critical': '🔴',
                            'high': '🟠',
                            'medium': '🟡',
                            'low': '🟢'
                        }.get(alert.alert_level, '⚪')
                        time_ago = timezone.now() - alert.created_at
                        if time_ago.total_seconds() < 3600:
                            time_str = f"il y a {int(time_ago.total_seconds()/60)} min"
                        elif time_ago.total_seconds() < 86400:
                            time_str = f"il y a {int(time_ago.total_seconds()/3600)}h"
                        else:
                            time_str = f"il y a {time_ago.days} jour(s)"
                        response += f"\n{level_emoji} **{alert.incident.camera.name}**\n"
                        response += f"   {alert.message[:80]}\n"
                        response += f"   ⏰ {time_str}\n"
            
            return {
                'response': response,
                'type': 'alerts',
                'data': {
                    'total': active_alerts.count(),
                    'by_level': {
                        'critical': critical,
                        'high': high,
                        'medium': medium,
                        'low': low
                    }
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des alertes: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des alertes. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_incidents_info(self, message: str) -> Dict:
        """Récupère les informations sur les incidents."""
        try:
            today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            if 'aujourd\'hui' in message.lower() or 'today' in message.lower() or 'ce jour' in message.lower():
                incidents = Incident.objects.filter(timestamp__gte=today_start)
                period = "aujourd'hui"
            elif 'résolu' in message.lower() or 'resolved' in message.lower():
                incidents = Incident.objects.filter(is_resolved=True)
                period = "résolus"
            elif 'en cours' in message.lower() or 'pending' in message.lower() or 'ouvert' in message.lower():
                incidents = Incident.objects.filter(is_resolved=False)
                period = "en cours"
            else:
                incidents = Incident.objects.all()
                period = "tous"
            
            incidents = incidents.order_by('-timestamp')[:20]
            count = incidents.count()
            
            if count == 0:
                response = f"✅ **Aucun incident {period}**\n\nLe système fonctionne normalement."
            else:
                response = (
                    f"⚠️ **Incidents {period}**\n\n"
                    f"**Total:** {count} incident(s)\n\n"
                )
                
                # Grouper par type
                by_type = {}
                for inc in incidents:
                    inc_type = inc.get_incident_type_display()
                    by_type[inc_type] = by_type.get(inc_type, 0) + 1
                
                if by_type:
                    response += "**Par type:**\n"
                    for inc_type, cnt in sorted(by_type.items(), key=lambda x: x[1], reverse=True):
                        response += f"• {inc_type}: {cnt}\n"
                    response += "\n"
                
                response += "**Derniers incidents:**\n"
                for incident in incidents[:10]:
                    status_emoji = "✅" if incident.is_resolved else "🔴"
                    time_ago = timezone.now() - incident.timestamp
                    if time_ago.total_seconds() < 3600:
                        time_str = f"il y a {int(time_ago.total_seconds()/60)} min"
                    elif time_ago.total_seconds() < 86400:
                        time_str = f"il y a {int(time_ago.total_seconds()/3600)}h"
                    else:
                        time_str = incident.timestamp.strftime('%d/%m/%Y %H:%M')
                    
                    response += (
                        f"\n{status_emoji} **{incident.get_incident_type_display()}**\n"
                        f"   📹 {incident.camera.name}\n"
                        f"   ⏰ {time_str}\n"
                    )
                    if incident.description:
                        response += f"   📝 {incident.description[:60]}...\n"
            
            return {
                'response': response,
                'type': 'incidents',
                'data': {
                    'count': incidents.count(),
                    'incidents': [
                        {
                            'id': inc.id,
                            'type': inc.incident_type,
                            'camera': inc.camera.name,
                            'resolved': inc.is_resolved,
                            'timestamp': inc.timestamp.isoformat()
                        }
                        for inc in incidents
                    ]
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des incidents: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des incidents. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_detections_info(self, message: str) -> Dict:
        """Récupère les informations sur les détections YOLO."""
        try:
            # Détecter la période demandée
            if 'aujourd\'hui' in message.lower() or 'today' in message.lower():
                since = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
                period = "aujourd'hui"
            elif '1h' in message.lower() or 'heure' in message.lower():
                since = timezone.now() - timedelta(hours=1)
                period = "dernière heure"
            else:
                since = timezone.now() - timedelta(hours=24)
                period = "24h"
            
            detections = AIDetection.objects.filter(timestamp__gte=since)
            total = detections.count()
            
            if total == 0:
                response = f"🤖 **Détections IA ({period})**\n\nAucune détection enregistrée.\n\n💡 **Astuce:** Activez YOLO sur une caméra USB pour commencer les détections."
            else:
                # Par type avec emojis
                by_type = detections.values('detection_type').annotate(
                    count=Count('id')
                ).order_by('-count')
                
                type_emojis = {
                    'person': '👤',
                    'car': '🚗',
                    'truck': '🚚',
                    'bus': '🚌',
                    'motorcycle': '🏍️',
                    'bicycle': '🚲',
                    'dog': '🐕',
                    'cat': '🐱',
                    'bag': '🎒',
                    'backpack': '🎒',
                    'handbag': '👜',
                    'suitcase': '🧳'
                }
                
                type_names = {
                    'person': 'Personne',
                    'car': 'Voiture',
                    'truck': 'Camion',
                    'bus': 'Bus',
                    'motorcycle': 'Moto',
                    'bicycle': 'Vélo',
                    'dog': 'Chien',
                    'cat': 'Chat',
                    'bag': 'Sac',
                    'backpack': 'Sac à dos',
                    'handbag': 'Sac à main',
                    'suitcase': 'Valise'
                }
                
                response = (
                    f"🤖 **Détections IA ({period})**\n\n"
                    f"**Total:** {total} détection(s)\n\n"
                    f"**Répartition:**\n"
                )
                
                for item in by_type[:10]:
                    det_type = item['detection_type']
                    emoji = type_emojis.get(det_type, '📦')
                    name = type_names.get(det_type, det_type)
                    count = item['count']
                    percentage = round((count / total * 100), 1) if total > 0 else 0
                    response += f"{emoji} {name}: {count} ({percentage}%)\n"
                
                # Dernières détections
                recent = detections.order_by('-timestamp')[:5]
                if recent.exists():
                    response += "\n**Dernières détections:**\n"
                    for det in recent:
                        emoji = type_emojis.get(det.detection_type, '📦')
                        name = type_names.get(det.detection_type, det.detection_type)
                        conf_pct = int(det.confidence * 100)
                        time_ago = timezone.now() - det.timestamp
                        if time_ago.total_seconds() < 60:
                            time_str = "à l'instant"
                        elif time_ago.total_seconds() < 3600:
                            time_str = f"il y a {int(time_ago.total_seconds()/60)} min"
                        else:
                            time_str = f"il y a {int(time_ago.total_seconds()/3600)}h"
                        response += f"\n{emoji} {name} ({conf_pct}%) - {det.camera.name}\n"
                        response += f"   ⏰ {time_str}\n"
            
            return {
                'response': response,
                'type': 'detections',
                'data': {
                    'total': detections.count(),
                    'by_type': [
                        {
                            'type': item['detection_type'],
                            'count': item['count']
                        }
                        for item in by_type
                    ]
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération des détections: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des détections. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_system_status(self) -> Dict:
        """Récupère le statut général du système."""
        try:
            total_cameras = Camera.objects.count()
            active_cameras = Camera.objects.filter(status='active').count()
            incidents_pending = Incident.objects.filter(is_resolved=False).count()
            active_alerts = Alert.objects.filter(is_acknowledged=False).count()
            
            status_emoji = "🟢" if active_cameras > 0 and incidents_pending == 0 else "🟡"
            
            response = (
                f"{status_emoji} **Statut du système**\n\n"
                f"🎥 Caméras: {active_cameras}/{total_cameras} actives\n"
                f"⚠️ Incidents en attente: {incidents_pending}\n"
                f"🚨 Alertes actives: {active_alerts}\n\n"
            )
            
            if active_cameras == 0:
                response += "⚠️ Aucune caméra active!"
            elif incidents_pending > 5:
                response += "⚠️ Nombre élevé d'incidents en attente!"
            else:
                response += "✅ Système opérationnel"
            
            return {
                'response': response,
                'type': 'status',
                'data': {
                    'operational': active_cameras > 0 and incidents_pending < 5,
                    'active_cameras': active_cameras,
                    'total_cameras': total_cameras,
                    'pending_incidents': incidents_pending,
                    'active_alerts': active_alerts
                }
            }
            
        except Exception as e:
            logger.exception(f"Erreur lors de la récupération du statut: {e}")
            return {
                'response': "❌ Erreur lors de la récupération du statut. Veuillez réessayer.",
                'type': 'error',
                'data': {'error': str(e)}
            }
    
    def _get_help(self) -> Dict:
        """Retourne l'aide du chatbot avec toutes les fonctionnalités."""
        response = (
            "🤖 **Chatbot SECURIVISION - Aide Complète**\n\n"
            "👋 **Salutations:**\n"
            "  • \"Bonjour\", \"Salut\", \"Hello\"\n"
            "  • \"Comment ça va ?\"\n\n"
            "📊 **Statistiques:**\n"
            "  • \"Statistiques du système\"\n"
            "  • \"Combien d'alertes ?\"\n"
            "  • \"Vue d'ensemble\"\n"
            "  • \"Métriques\"\n\n"
            "📹 **Caméras:**\n"
            "  • \"Liste des caméras\"\n"
            "  • \"Statut de la caméra USB\"\n"
            "  • \"Caméras actives\"\n"
            "  • \"Quelle caméra fonctionne ?\"\n\n"
            "🎥 **Vidéos & Streaming:**\n"
            "  • \"Informations sur les vidéos\"\n"
            "  • \"Qualité vidéo\"\n"
            "  • \"Streaming en temps réel\"\n"
            "  • \"Enregistrements vidéo\"\n"
            "  • \"Résolution des caméras\"\n\n"
            "🚨 **Alertes:**\n"
            "  • \"Alertes actives\"\n"
            "  • \"Alertes critiques\"\n"
            "  • \"Alertes élevées\"\n\n"
            "⚠️ **Incidents:**\n"
            "  • \"Incidents aujourd'hui\"\n"
            "  • \"Incidents en cours\"\n"
            "  • \"Incidents résolus\"\n"
            "  • \"Historique des incidents\"\n\n"
            "🤖 **Détections IA:**\n"
            "  • \"Détections récentes\"\n"
            "  • \"Détections YOLO\"\n"
            "  • \"Détections aujourd'hui\"\n"
            "  • \"Qu'est-ce qui est détecté ?\"\n\n"
            "⚙️ **Statut:**\n"
            "  • \"Statut du système\"\n"
            "  • \"Tout va bien ?\"\n"
            "  • \"Le système fonctionne ?\"\n\n"
            "💡 **Astuce:** Posez vos questions en langage naturel, je comprends !\n"
            "💡 Exemples: \"Salut ! Combien de caméras sont actives ?\""
        )
        
        return {
            'response': response,
            'type': 'help'
        }
    
    def _get_analytics_info(self, message: str) -> Dict:
        """Récupère les informations analytiques du dashboard."""
        try:
            from django.db.models import Count, Avg
            from django.db.models.functions import TruncDay
            
            # Statistiques quotidiennes (7 derniers jours)
            since_7d = timezone.now() - timedelta(days=7)
            daily_incidents = Incident.objects.filter(
                timestamp__gte=since_7d
            ).annotate(
                date=TruncDay('timestamp')
            ).values('date').annotate(
                count=Count('id')
            ).order_by('date')
            
            # Incidents par type
            incidents_by_type = Incident.objects.filter(
                timestamp__gte=since_7d
            ).values('incident_type').annotate(
                count=Count('id')
            ).order_by('-count')
            
            # Détections par type (24h)
            since_24h = timezone.now() - timedelta(hours=24)
            detections_by_type = AIDetection.objects.filter(
                timestamp__gte=since_24h
            ).values('detection_type').annotate(
                count=Count('id')
            ).order_by('-count')[:5]
            
            response = (
                f"📊 **Analytics SECURIVISION**\n\n"
                f"**📈 Évolution (7 jours):**\n"
            )
            
            if daily_incidents:
                for day in daily_incidents:
                    date_str = day['date'].strftime('%d/%m') if day['date'] else 'N/A'
                    response += f"   • {date_str}: {day['count']} incident(s)\n"
            else:
                response += "   Aucun incident cette semaine\n"
            
            response += f"\n**📊 Répartition par type:**\n"
            type_map = {
                'motion': 'Mouvement',
                'intrusion': 'Intrusion',
                'object': 'Objet',
                'fire': 'Feu',
                'other': 'Autre'
            }
            for item in incidents_by_type[:5]:
                inc_type = type_map.get(item['incident_type'], item['incident_type'])
                response += f"   • {inc_type}: {item['count']}\n"
            
            if detections_by_type:
                response += f"\n**🤖 Détections IA (24h):**\n"
                for item in detections_by_type:
                    response += f"   • {item['detection_type']}: {item['count']}\n"
            
            response += "\n💡 Consultez la page Analytics pour des graphiques détaillés !"
            
            return {
                'response': response,
                'type': 'analytics',
                'data': {
                    'daily_incidents': list(daily_incidents),
                    'incidents_by_type': list(incidents_by_type),
                    'detections_by_type': list(detections_by_type)
                }
            }
            
        except Exception as e:
            logger.error(f"Erreur analytics: {e}")
            return {
                'response': "❌ Erreur lors de la récupération des analytics.",
                'type': 'error'
            }
    
    def _get_default_response(self, message: str = "") -> Dict:
        """Réponse par défaut avec suggestions intelligentes et compréhension améliorée."""
        message_lower = message.lower()
        
        # Détecter des mots-clés pour suggérer des réponses
        suggestions = []
        
        if any(word in message_lower for word in ['caméra', 'camera', 'vidéo', 'video']):
            suggestions.extend([
                "• \"Liste des caméras\"",
                "• \"Statut des caméras\"",
                "• \"Informations sur les vidéos\""
            ])
        
        if any(word in message_lower for word in ['combien', 'nombre', 'statistique', 'stats']):
            suggestions.extend([
                "• \"Statistiques du système\"",
                "• \"Combien d'alertes ?\"",
                "• \"Combien de caméras actives ?\""
            ])
        
        if any(word in message_lower for word in ['problème', 'erreur', 'bug', 'ne fonctionne pas']):
            suggestions.extend([
                "• \"Statut du système\"",
                "• \"Alertes actives\"",
                "• \"Incidents en cours\""
            ])
        
        if any(word in message_lower for word in ['détection', 'yolo', 'ia', 'intelligence']):
            suggestions.extend([
                "• \"Détections récentes\"",
                "• \"Détections YOLO\"",
                "• \"Détections aujourd'hui\""
            ])
        
        if any(word in message_lower for word in ['graphique', 'graph', 'rapport', 'analytics']):
            suggestions.extend([
                "• \"Analytics du système\"",
                "• \"Rapport des incidents\"",
                "• \"Évolution des détections\""
            ])
        
        # Suggestions par défaut si aucune détection
        if not suggestions:
            suggestions = [
                "• \"Statistiques du système\"",
                "• \"Liste des caméras\"",
                "• \"Alertes actives\"",
                "• \"Incidents aujourd'hui\"",
                "• \"Analytics\""
            ]
        
        # Réponse personnalisée avec suggestions contextuelles
        if suggestions:
            response = (
                "🤖 Je n'ai pas bien compris votre question, mais voici quelques suggestions:\n\n"
                + "\n".join(suggestions[:5]) + "\n\n"
                "💡 Tapez \"aide\" pour voir toutes les commandes disponibles.\n"
                "💡 Vous pouvez aussi me saluer avec \"bonjour\" ou \"salut\" !\n"
                "💡 Posez vos questions en langage naturel, je comprends !"
            )
        else:
            response = (
                "🤖 Je n'ai pas bien compris votre question.\n\n"
                "Essayez de me demander:\n"
                "• \"Statistiques du système\"\n"
                "• \"Liste des caméras\"\n"
                "• \"Alertes actives\"\n"
                "• \"Incidents aujourd'hui\"\n"
                "• \"Analytics\"\n\n"
                "Tapez \"aide\" pour voir toutes les commandes disponibles."
            )
        
        return {
            'response': response,
            'type': 'default'
        }


# Instance globale du chatbot
chatbot = SecurityChatbot()

