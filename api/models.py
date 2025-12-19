from django.db import models

class Camera(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Maintenance'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="Nom de la caméra")
    ip_address = models.GenericIPAddressField(verbose_name="Adresse IP", null=True, blank=True)
    location = models.CharField(max_length=200, verbose_name="Localisation")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='active',
        verbose_name="Statut"
    )
    is_active = models.BooleanField(default=True, verbose_name="Active")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Caméra"
        verbose_name_plural = "Caméras"
    
    def __str__(self):
        return f"{self.name} - {self.location}"
    
    def is_private_zone(self):
        """Vérifie si la caméra est en zone privée"""
        location = self.location or ''
        # Chercher "Priv" dans la chaîne (fonctionne avec "Privée", "Privé", "Privee", etc.)
        return 'priv' in location.lower() or 'Priv' in location
    
    def is_main_zone(self):
        """Vérifie si la caméra est en zone principale"""
        location_lower = (self.location or '').lower()
        main_keywords = ['principale', 'principal', 'main']
        return any(keyword in location_lower for keyword in main_keywords)
    
    def get_zone_type(self):
        """Retourne le type de zone"""
        if self.is_private_zone():
            return 'privée'
        elif self.is_main_zone():
            return 'principale'
        return 'inconnue'

class Incident(models.Model):
    INCIDENT_TYPES = [
        ('motion', 'Détection de mouvement'),
        ('intrusion', 'Intrusion détectée'),
        ('object', 'Objet suspect'),
        ('fire', 'Début d\'incendie'),
        ('other', 'Autre'),
    ]
    
    camera = models.ForeignKey(
        Camera, 
        on_delete=models.CASCADE, 
        verbose_name="Caméra source",
        related_name='incidents'
    )
    incident_type = models.CharField(
        max_length=20, 
        choices=INCIDENT_TYPES,
        verbose_name="Type d'incident"
    )
    description = models.TextField(verbose_name="Description", blank=True)
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Horodatage")
    is_resolved = models.BooleanField(default=False, verbose_name="Résolu")
    severity = models.CharField(
        max_length=20,
        choices=[
            ('low', 'Faible'),
            ('medium', 'Moyen'),
            ('high', 'Élevé'),
            ('critical', 'Critique'),
        ],
        default='medium',
        verbose_name="Sévérité"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('detected', 'Détecté'),
            ('investigating', 'En cours d\'investigation'),
            ('resolved', 'Résolu'),
            ('false_positive', 'Faux positif'),
        ],
        default='detected',
        verbose_name="Statut"
    )
    
    class Meta:
        verbose_name = "Incident"
        verbose_name_plural = "Incidents"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Incident {self.get_incident_type_display()} - {self.camera.name}"

class Alert(models.Model):
    ALERT_LEVELS = [
        ('low', 'Faible'),
        ('medium', 'Moyen'),
        ('high', 'Élevé'),
        ('critical', 'Critique'),
    ]
    
    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        verbose_name="Incident associé",
        related_name='alerts'
    )
    alert_level = models.CharField(
        max_length=20,
        choices=ALERT_LEVELS,
        default='medium',
        verbose_name="Niveau d'alerte"
    )
    message = models.TextField(verbose_name="Message d'alerte")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    is_acknowledged = models.BooleanField(default=False, verbose_name="Accusé de réception")
    
    class Meta:
        verbose_name = "Alerte"
        verbose_name_plural = "Alertes"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Alerte {self.get_alert_level_display()} - {self.incident.camera.name}"

class AIDetection(models.Model):
    """
    Modèle pour stocker les détections YOLO en temps réel.
    """
    DETECTION_TYPES = [
        ('person', 'Personne'),
        ('car', 'Voiture'),
        ('truck', 'Camion'),
        ('bus', 'Bus'),
        ('motorcycle', 'Moto'),
        ('bicycle', 'Vélo'),
        ('dog', 'Chien'),
        ('cat', 'Chat'),
        ('bag', 'Sac'),
        ('backpack', 'Sac à dos'),
        ('handbag', 'Sac à main'),
        ('suitcase', 'Valise'),
        ('other', 'Autre'),
    ]
    
    camera = models.ForeignKey(
        Camera,
        on_delete=models.CASCADE,
        verbose_name="Caméra source",
        related_name='ai_detections'
    )
    detection_type = models.CharField(
        max_length=20,
        choices=DETECTION_TYPES,
        verbose_name="Type de détection"
    )
    confidence = models.FloatField(
        verbose_name="Confiance",
        help_text="Score de confiance de la détection (0.0 à 1.0)"
    )
    bbox_x = models.FloatField(verbose_name="Position X", default=0.0)
    bbox_y = models.FloatField(verbose_name="Position Y", default=0.0)
    bbox_width = models.FloatField(verbose_name="Largeur", default=0.0)
    bbox_height = models.FloatField(verbose_name="Hauteur", default=0.0)
    timestamp = models.DateTimeField(auto_now_add=True, verbose_name="Horodatage")
    
    class Meta:
        verbose_name = "Détection IA"
        verbose_name_plural = "Détections IA"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp', 'camera']),
            models.Index(fields=['detection_type', 'confidence']),
        ]
    
    def __str__(self):
        return f"{self.get_detection_type_display()} ({self.confidence:.2%}) - {self.camera.name}"


class IncidentPhoto(models.Model):
    """
    Photos séquentielles d'un incident (5 photos max)
    """
    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        verbose_name="Incident associé",
        related_name='photos'
    )
    photo_index = models.IntegerField(
        verbose_name="Index de la photo",
        help_text="Position dans la séquence (1-5)"
    )
    photo_data = models.TextField(
        verbose_name="Données photo (base64)",
        help_text="Image encodée en base64"
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Horodatage"
    )
    
    class Meta:
        verbose_name = "Photo d'incident"
        verbose_name_plural = "Photos d'incidents"
        ordering = ['incident', 'photo_index']
        unique_together = [['incident', 'photo_index']]
    
    def __str__(self):
        return f"Photo {self.photo_index} - Incident {self.incident.id}"


class HybridAnalysis(models.Model):
    """
    Analyse hybride YOLO + Gemini avec intelligence contextuelle
    """
    camera = models.ForeignKey(
        Camera,
        on_delete=models.CASCADE,
        verbose_name="Caméra source",
        related_name='hybrid_analyses'
    )
    user = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Utilisateur"
    )
    yolo_detections = models.JSONField(
        default=list,
        verbose_name="Détections YOLO"
    )
    gemini_analysis = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Analyse Gemini"
    )
    context_analysis = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Analyse contextuelle"
    )
    risk_level = models.IntegerField(
        default=0,
        verbose_name="Niveau de risque (0-10)"
    )
    is_real_incident = models.BooleanField(
        default=False,
        verbose_name="Incident réel"
    )
    processing_time = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Temps de traitement"
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Horodatage"
    )
    
    class Meta:
        verbose_name = "Analyse hybride"
        verbose_name_plural = "Analyses hybrides"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Analyse {self.id} - Caméra {self.camera.name} - Risque: {self.risk_level}"


class ChatConversation(models.Model):
    """
    Conversations avec le chatbot
    """
    user = models.ForeignKey(
        'auth.User',
        on_delete=models.CASCADE,
        verbose_name="Utilisateur",
        related_name='chat_conversations'
    )
    user_message = models.TextField(
        verbose_name="Message utilisateur"
    )
    bot_response = models.TextField(
        verbose_name="Réponse du bot"
    )
    intent = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Intention détectée"
    )
    context_snapshot = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Contexte système"
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Horodatage"
    )
    
    class Meta:
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"Conversation {self.id} - {self.user.username} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"


class IncidentCapture(models.Model):
    """
    Captures d'images séquentielles lors d'un incident
    Permet de conserver les preuves visuelles avec détections YOLO
    """
    incident = models.ForeignKey(
        Incident,
        on_delete=models.CASCADE,
        verbose_name="Incident associé",
        related_name='captures'
    )
    image_data = models.TextField(
        verbose_name="Données image (base64)",
        help_text="Image encodée en base64"
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Horodatage"
    )
    sequence_number = models.IntegerField(
        verbose_name="Numéro de séquence",
        help_text="Position dans la séquence (1 à 5)"
    )
    detection_overlay = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Données de détection YOLO",
        help_text="Détections avec bbox, confiance, types"
    )
    has_detections = models.BooleanField(
        default=False,
        verbose_name="Contient des détections"
    )
    detection_count = models.IntegerField(
        default=0,
        verbose_name="Nombre de détections"
    )
    
    class Meta:
        verbose_name = "Capture d'incident"
        verbose_name_plural = "Captures d'incidents"
        ordering = ['incident', 'sequence_number']
        # ⚠️ SUPPRIMÉ : unique_together pour permettre plusieurs captures avec même sequence_number
        # unique_together = [['incident', 'sequence_number']]  # Supprimé pour éviter les erreurs de contrainte
        indexes = [
            models.Index(fields=['incident', 'sequence_number']),
            models.Index(fields=['-timestamp']),
        ]
    
    def __str__(self):
        return f"Capture #{self.sequence_number} - Incident {self.incident.id}"
    
    def get_image_url(self):
        """Retourne l'URL de l'image"""
        return f"/api/captures/{self.id}/image/"
    
    def get_thumbnail_url(self):
        """Retourne l'URL de la miniature"""
        return f"/api/captures/{self.id}/thumbnail/"


class SystemConfig(models.Model):
    """
    Configuration système pour stocker les paramètres
    """
    key = models.CharField(max_length=100, unique=True, verbose_name="Clé de configuration")
    value = models.TextField(verbose_name="Valeur", blank=True)
    value_type = models.CharField(
        max_length=20,
        choices=[
            ('string', 'Chaîne de caractères'),
            ('integer', 'Nombre entier'),
            ('boolean', 'Booléen'),
            ('json', 'JSON'),
        ],
        default='string',
        verbose_name="Type de valeur"
    )
    description = models.TextField(verbose_name="Description", blank=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Dernière mise à jour")
    
    class Meta:
        verbose_name = "Configuration système"
        verbose_name_plural = "Configurations système"
        ordering = ['key']
    
    def __str__(self):
        return f"{self.key} = {self.value}"
    
    def get_value(self):
        """Retourne la valeur avec le bon type"""
        if self.value_type == 'boolean':
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.value_type == 'integer':
            try:
                return int(self.value)
            except:
                return 0
        elif self.value_type == 'json':
            import json
            try:
                return json.loads(self.value)
            except:
                return {}
        return self.value
    
    @classmethod
    def get_config(cls, key, default=None):
        """Récupère une configuration par sa clé"""
        try:
            config = cls.objects.get(key=key)
            return config.get_value()
        except cls.DoesNotExist:
            return default
    
    @classmethod
    def set_config(cls, key, value, value_type='string', description=''):
        """Définit une configuration"""
        config, created = cls.objects.get_or_create(key=key)
        config.value = str(value)
        config.value_type = value_type
        if description:
            config.description = description
        config.save()
        return config


class SystemSettings(models.Model):
    """
    Paramètres système pour les notifications email (singleton)
    """
    email_notifications_enabled = models.BooleanField(
        default=False, 
        verbose_name="Activer notifications email"
    )
    email_recipients = models.TextField(
        default="Mouhamed.Diop@emines.um6p.ma",
        verbose_name="Destinataires emails (séparés par des virgules)",
        help_text="Exemple: email1@example.com,email2@example.com"
    )
    email_from = models.EmailField(
        default="noreply@securivision.ma",
        verbose_name="Email expéditeur"
    )
    
    class Meta:
        verbose_name = "Paramètres système"
        verbose_name_plural = "Paramètres système"
    
    def save(self, *args, **kwargs):
        # S'assurer qu'il n'y a qu'un seul objet SystemSettings
        if not self.pk and SystemSettings.objects.exists():
            # Mettre à jour l'objet existant
            existing = SystemSettings.objects.first()
            existing.email_notifications_enabled = self.email_notifications_enabled
            existing.email_recipients = self.email_recipients
            existing.email_from = self.email_from
            existing.save()
            return existing
        return super().save(*args, **kwargs)
    
    @classmethod
    def get_settings(cls):
        """Retourne les paramètres système (singleton)"""
        obj, created = cls.objects.get_or_create(
            defaults={
                'email_notifications_enabled': False,
                'email_recipients': 'Mouhamed.Diop@emines.um6p.ma',
                'email_from': 'noreply@securivision.ma'
            }
        )
        return obj
    
    def __str__(self):
        return "Paramètres système"

