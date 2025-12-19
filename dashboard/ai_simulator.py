import json
from datetime import datetime

class SECURIVISIONAISimulator:
    def __init__(self):
        self.system_status = {
            'cameras_online': 2,
            'cameras_total': 2,
            'incidents_today': 3,
            'system_health': 'optimal'
        }
        
        self.response_templates = {
            'greeting': "Bonjour, je suis l'assistant SECURIVISION. Le système surveille actuellement {cameras_online}/{cameras_total} caméras avec {incidents_today} incidents aujourd'hui.",
            
            'status': "**Statut système**\n• Caméras: {cameras_online}/{cameras_total} en ligne\n• Incidents aujourd'hui: {incidents_today}\n• Santé système: {system_health}\n• Dernière mise à jour: {timestamp}",
            
            'incident': "**Détection d'incident**\nType: Mouvement inhabituel\nLocalisation: Zone d'entrée principale\nCaméra: Caméra 1\nHeure: {timestamp}\nStatut: En investigation",
            
            'help': "**Commandes disponibles:**\n• 'statut' - Statut du système\n• 'incidents' - Derniers incidents\n• 'caméras' - État des caméras\n• 'aide' - Voir cette aide\n• 'rapport' - Générer un rapport",
            
            'unknown': "Je n'ai pas compris votre demande. Tapez 'aide' pour voir les commandes disponibles."
        }
    
    def process_message(self, user_message):
        """Traite le message utilisateur et retourne une réponse simulée"""
        message_lower = user_message.lower()
        timestamp = datetime.now().strftime("%H:%M:%S")
        
        # Mettre à jour les données système (simulation)
        self._update_system_data()
        
        # Logique de réponse
        if any(word in message_lower for word in ['bonjour', 'salut', 'hello', 'coucou']):
            return self._format_response('greeting', timestamp)
        
        elif any(word in message_lower for word in ['statut', 'status', 'état', 'system']):
            return self._format_response('status', timestamp)
        
        elif any(word in message_lower for word in ['incident', 'alerte', 'problème', 'anomalie']):
            return self._format_response('incident', timestamp)
        
        elif any(word in message_lower for word in ['aide', 'help', 'commandes', 'menu']):
            return self._format_response('help', timestamp)
        
        elif any(word in message_lower for word in ['caméra', 'camera', 'vidéo', 'video']):
            return f"**État des caméras:**\n• Caméra 1 (Entrée): En ligne\n• Caméra 2 (Parking): En ligne\n• Dernière vérification: {timestamp}"
        
        else:
            return self.response_templates['unknown']
    
    def _format_response(self, template_key, timestamp):
        """Formate la réponse avec les données système"""
        template = self.response_templates[template_key]
        return template.format(
            cameras_online=self.system_status['cameras_online'],
            cameras_total=self.system_status['cameras_total'],
            incidents_today=self.system_status['incidents_today'],
            system_health=self.system_status['system_health'],
            timestamp=timestamp
        )
    
    def _update_system_data(self):
        """Simule la mise à jour des données système"""
        # Simulation de variations aléatoires
        import random
        self.system_status['incidents_today'] = random.randint(0, 5)
        self.system_status['system_health'] = random.choice(['optimal', 'stable', 'degraded'])

