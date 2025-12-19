from django.test import TestCase
from django.utils import timezone
from .models import Camera, Incident, Alert

class ModelTests(TestCase):
    def setUp(self):
        """Configuration initiale pour tous les tests"""
        self.camera = Camera.objects.create(
            name="Caméra de test",
            ip_address="192.168.1.200",
            location="Salle de test",
            status="active"
        )
    
    def test_create_camera(self):
        """Test de création d'une caméra"""
        self.assertEqual(self.camera.name, "Caméra de test")
        self.assertEqual(self.camera.ip_address, "192.168.1.200")
        self.assertEqual(self.camera.status, "active")
        self.assertTrue(self.camera.created_at)
    
    def test_create_incident(self):
        """Test de création d'un incident"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="motion",
            description="Mouvement détecté pendant le test"
        )
        
        self.assertEqual(incident.camera, self.camera)
        self.assertEqual(incident.incident_type, "motion")
        self.assertFalse(incident.is_resolved)
        self.assertTrue(incident.timestamp)
    
    def test_create_alert(self):
        """Test de création d'une alerte"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="intrusion",
            description="Test d'alerte"
        )
        
        alert = Alert.objects.create(
            incident=incident,
            alert_level="high",
            message="Alerte de test - niveau élevé"
        )
        
        self.assertEqual(alert.incident, incident)
        self.assertEqual(alert.alert_level, "high")
        self.assertFalse(alert.is_acknowledged)
        self.assertTrue(alert.created_at)
    
    def test_incident_str_representation(self):
        """Test de la représentation textuelle d'un incident"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="intrusion",
            description="Test représentation"
        )
        
        expected_str = f"Incident intrusion - {self.camera.name}"
        self.assertEqual(str(incident), expected_str)
    
    def test_alert_str_representation(self):
        """Test de la représentation textuelle d'une alerte"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="motion",
            description="Test alerte"
        )
        
        alert = Alert.objects.create(
            incident=incident,
            alert_level="medium",
            message="Test représentation alerte"
        )
        
        expected_str = f"Alerte medium - {incident.camera.name}"
        self.assertEqual(str(alert), expected_str)