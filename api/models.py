from django.db import models

class Camera(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('maintenance', 'Maintenance'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="Nom de la caméra")
    ip_address = models.GenericIPAddressField(verbose_name="Adresse IP")
    location = models.CharField(max_length=200, verbose_name="Localisation")
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default='active',
        verbose_name="Statut"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Caméra"
        verbose_name_plural = "Caméras"
    
    def __str__(self):
        return f"{self.name} - {self.location}"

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