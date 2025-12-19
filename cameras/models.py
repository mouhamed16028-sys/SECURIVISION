from django.db import models


class Camera(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)  # Contient "Zone Privée" ou "Zone Principale"
    ip_address = models.CharField(max_length=50, default='127.0.0.1')
    usb_port = models.CharField(max_length=10, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.name} ({self.location})"
    
    def is_private_zone(self):
        """Vérifie si la caméra est en zone privée"""
        location = self.location or ''
        return 'Priv' in location or 'priv' in location.lower()
    
    def is_main_zone(self):
        """Vérifie si la caméra est en zone principale"""
        location_lower = self.location.lower()
        main_keywords = ['principale', 'principal', 'main']
        return any(keyword in location_lower for keyword in main_keywords)
    
    def get_zone_type(self):
        """Retourne le type de zone"""
        if self.is_private_zone():
            return 'privée'
        elif self.is_main_zone():
            return 'principale'
        return 'inconnue'


class AuthorizedPerson(models.Model):
    """Personnes autorisées à accéder à la zone privée"""
    name = models.CharField(max_length=100, verbose_name="Nom complet")
    employee_id = models.CharField(max_length=50, blank=True, null=True, verbose_name="Matricule")
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name="Département")
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.name} ({self.employee_id or 'Sans matricule'})"
    
    class Meta:
        verbose_name = "Personne Autorisée"
        verbose_name_plural = "Personnes Autorisées"
        ordering = ['name']


class FaceEncoding(models.Model):
    """Encodages faciaux pour reconnaissance"""
    person = models.ForeignKey(AuthorizedPerson, on_delete=models.CASCADE, related_name='face_encodings')
    encoding = models.TextField(verbose_name="Encodage facial (JSON)")
    encoding_type = models.CharField(max_length=50, default="facenet", verbose_name="Type d'encodage")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Encodage pour {self.person.name}"
    
    def get_encoding_array(self):
        """Convertit l'encodage JSON en array numpy"""
        import json
        import numpy as np
        try:
            return np.array(json.loads(self.encoding))
        except:
            return None
    
    class Meta:
        verbose_name = "Encodage Facial"
        verbose_name_plural = "Encodages Faciaux"
        ordering = ['-created_at']


class AccessAttempt(models.Model):
    """Enregistre toutes les tentatives d'accès à la zone privée"""
    ACCESS_RESULTS = [
        ('authorized', 'Autorisé'),
        ('unauthorized', 'Non autorisé'),
        ('no_face', 'Aucun visage détecté'),
        ('error', 'Erreur de reconnaissance'),
    ]
    
    INCIDENT_TYPES = [
        ('none', 'Aucun'),
        ('intrusion_zone_privee', 'Intrusion Zone Privée'),
        ('acces_hors_heures', 'Accès Hors Heures'),
        ('intrusion_critique', 'Intrusion Critique'),
    ]
    
    camera = models.ForeignKey(
        Camera,
        on_delete=models.CASCADE,
        verbose_name="Caméra",
        related_name='access_attempts'
    )
    person = models.ForeignKey(
        AuthorizedPerson,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Personne reconnue",
        related_name='access_attempts'
    )
    access_result = models.CharField(
        max_length=20,
        choices=ACCESS_RESULTS,
        verbose_name="Résultat de l'accès"
    )
    recognition_score = models.FloatField(
        null=True,
        blank=True,
        verbose_name="Score de reconnaissance",
        help_text="Score de similarité (0.0 à 1.0)"
    )
    face_detected = models.BooleanField(
        default=False,
        verbose_name="Visage détecté"
    )
    incident_type = models.CharField(
        max_length=50,
        choices=INCIDENT_TYPES,
        default='none',
        verbose_name="Type d'incident créé"
    )
    incident = models.ForeignKey(
        'api.Incident',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Incident associé",
        related_name='access_attempts'
    )
    timestamp = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Horodatage"
    )
    hour = models.IntegerField(
        verbose_name="Heure",
        help_text="Heure de la tentative (0-23)"
    )
    zone_type = models.CharField(
        max_length=20,
        verbose_name="Type de zone",
        help_text="privée, principale, inconnue"
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Métadonnées",
        help_text="Informations supplémentaires (embedding size, etc.)"
    )
    
    class Meta:
        verbose_name = "Tentative d'Accès"
        verbose_name_plural = "Tentatives d'Accès"
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['-timestamp', 'camera'], name='acc_attempt_ts_cam_idx'),
            models.Index(fields=['access_result', 'incident_type'], name='access_attempt_result_type_idx'),
            models.Index(fields=['person', 'timestamp'], name='acc_attempt_pers_ts_idx'),
        ]
    
    def __str__(self):
        person_name = self.person.name if self.person else "Inconnu"
        return f"{person_name} - {self.get_access_result_display()} - {self.timestamp.strftime('%Y-%m-%d %H:%M')}"
    
    def is_authorized(self):
        """Retourne True si l'accès était autorisé"""
        return self.access_result == 'authorized'
    
    def created_incident(self):
        """Retourne True si un incident a été créé"""
        return self.incident is not None and self.incident_type != 'none'
