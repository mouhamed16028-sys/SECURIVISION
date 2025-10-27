from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status
from .models import Camera, Incident, Alert


# =========================================
# TESTS DES MODÈLES
# =========================================

class ModelTests(TestCase):
    """Tests pour les modèles de base"""
    
    def setUp(self):
        """Configuration initiale pour chaque test"""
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
        self.assertEqual(str(self.camera), "Caméra de test - Salle de test")
    
    def test_camera_str_representation(self):
        """Test de la représentation string d'une caméra"""
        camera = Camera.objects.create(
            name="Test Cam",
            ip_address="10.0.0.1",
            location="Hall",
            status="inactive"
        )
        self.assertEqual(str(camera), "Test Cam - Hall")
    
    def test_camera_default_status(self):
        """Test que le statut par défaut est 'active'"""
        camera = Camera.objects.create(
            name="Test",
            ip_address="192.168.1.1",
            location="Test"
        )
        self.assertEqual(camera.status, "active")
    
    def test_create_incident(self):
        """Test de création d'un incident"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="motion",
            description="Test de détection de mouvement",
            is_resolved=False
        )
        self.assertEqual(incident.camera, self.camera)
        self.assertEqual(incident.incident_type, "motion")
        self.assertEqual(incident.is_resolved, False)
    
    def test_incident_str_representation(self):
        """Test de la représentation string d'un incident"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="fire",
            description="Début d'incendie"
        )
        self.assertIn("Incident Début d'incendie", str(incident))
        self.assertIn(self.camera.name, str(incident))
    
    def test_create_alert(self):
        """Test de création d'une alerte"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="intrusion",
            description="Intrusion détectée"
        )
        alert = Alert.objects.create(
            incident=incident,
            alert_level="high",
            message="Alerte de sécurité"
        )
        self.assertEqual(alert.incident, incident)
        self.assertEqual(alert.alert_level, "high")
        self.assertEqual(alert.is_acknowledged, False)
    
    def test_alert_str_representation(self):
        """Test de la représentation string d'une alerte"""
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="object",
            description="Objet suspect"
        )
        alert = Alert.objects.create(
            incident=incident,
            alert_level="critical",
            message="Objet suspect détecté"
        )
        self.assertIn("Alerte Critique", str(alert))
        self.assertIn(self.camera.name, str(alert))
    
    def test_incident_ordering(self):
        """Test que les incidents sont triés par timestamp décroissant"""
        from django.utils import timezone
        import time
        
        incident1 = Incident.objects.create(
            camera=self.camera,
            incident_type="motion",
            description="Premier incident"
        )
        # Attendre un peu pour avoir un timestamp différent
        time.sleep(0.01)
        
        incident2 = Incident.objects.create(
            camera=self.camera,
            incident_type="intrusion",
            description="Deuxième incident"
        )
        
        # Vérifier que l'ordre est décroissant (le plus récent en premier)
        incidents = list(Incident.objects.all())
        self.assertIn(incident1, incidents)
        self.assertIn(incident2, incidents)
        # Le premier incident de la liste devrait être le plus récent
        self.assertTrue(incidents[0].timestamp >= incidents[1].timestamp)


# =========================================
# TESTS DES VUES API
# =========================================

class CameraAPITests(TestCase):
    """Tests pour l'API des caméras"""
    
    def setUp(self):
        """Configuration initiale"""
        self.client = APIClient()
        self.camera = Camera.objects.create(
            name="Caméra Test",
            ip_address="192.168.1.100",
            location="Salle 101",
            status="active"
        )
    
    def test_list_cameras(self):
        """Test de la liste des caméras"""
        response = self.client.get('/api/cameras/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['name'], "Caméra Test")
    
    def test_create_camera(self):
        """Test de création d'une caméra via API"""
        data = {
            'name': 'Nouvelle caméra',
            'ip_address': '192.168.1.50',
            'location': 'Parking',
            'status': 'active'
        }
        response = self.client.post('/api/cameras/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Camera.objects.count(), 2)
    
    def test_get_camera_detail(self):
        """Test du détail d'une caméra"""
        response = self.client.get(f'/api/cameras/{self.camera.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], "Caméra Test")
    
    def test_update_camera(self):
        """Test de modification d'une caméra"""
        data = {'name': 'Caméra Modifiée'}
        response = self.client.patch(f'/api/cameras/{self.camera.id}/', data)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.camera.refresh_from_db()
        self.assertEqual(self.camera.name, "Caméra Modifiée")
    
    def test_delete_camera(self):
        """Test de suppression d'une caméra"""
        response = self.client.delete(f'/api/cameras/{self.camera.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(Camera.objects.count(), 0)
    
    def test_filter_cameras_by_status(self):
        """Test du filtrage des caméras par statut"""
        # Créer une caméra inactive
        Camera.objects.create(
            name="Caméra inactive",
            ip_address="192.168.1.200",
            location="Test",
            status="inactive"
        )
        
        response = self.client.get('/api/cameras/?status=active')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['status'], "active")
    
    def test_search_cameras(self):
        """Test de la recherche de caméras"""
        Camera.objects.create(
            name="Caméra Park",
            ip_address="192.168.1.201",
            location="Parking"
        )
        
        response = self.client.get('/api/cameras/?search=park')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreater(len(response.data['results']), 0)


class IncidentAPITests(TestCase):
    """Tests pour l'API des incidents"""
    
    def setUp(self):
        """Configuration initiale"""
        self.client = APIClient()
        self.camera = Camera.objects.create(
            name="Caméra Incident",
            ip_address="192.168.1.50",
            location="Hall",
            status="active"
        )
    
    def test_list_incidents(self):
        """Test de la liste des incidents"""
        Incident.objects.create(
            camera=self.camera,
            incident_type="motion",
            description="Test"
        )
        
        response = self.client.get('/api/incidents/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_create_incident(self):
        """Test de création d'un incident via API"""
        data = {
            'camera': self.camera.id,
            'incident_type': 'fire',
            'description': 'Test d incendie',
            'is_resolved': False
        }
        response = self.client.post('/api/incidents/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Incident.objects.count(), 1)


class AlertAPITests(TestCase):
    """Tests pour l'API des alertes"""
    
    def setUp(self):
        """Configuration initiale"""
        self.client = APIClient()
        self.camera = Camera.objects.create(
            name="Caméra Alerte",
            ip_address="192.168.1.60",
            location="Entrée",
            status="active"
        )
        self.incident = Incident.objects.create(
            camera=self.camera,
            incident_type="intrusion",
            description="Intrusion détectée"
        )
    
    def test_list_alerts(self):
        """Test de la liste des alertes"""
        Alert.objects.create(
            incident=self.incident,
            alert_level="high",
            message="Test alerte"
        )
        
        response = self.client.get('/api/alerts/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_create_alert(self):
        """Test de création d'une alerte via API"""
        data = {
            'incident': self.incident.id,
            'alert_level': 'critical',
            'message': 'Alerte critique',
            'is_acknowledged': False
        }
        response = self.client.post('/api/alerts/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Alert.objects.count(), 1)


# =========================================
# TESTS DES WEBHOOKS
# =========================================

class IAWebhookTests(TestCase):
    """Tests pour le webhook des détections IA"""
    
    def setUp(self):
        """Configuration initiale"""
        self.client = APIClient()
        self.camera = Camera.objects.create(
            name="Caméra IA",
            ip_address="192.168.1.80",
            location="Test IA",
            status="active"
        )
    
    def test_receive_ia_detection(self):
        """Test de réception d'une détection IA"""
        data = {
            'camera_id': self.camera.id,
            'detection_type': 'motion',
            'confidence': 0.95,
            'description': 'Mouvement détecté',
            'timestamp': '2024-01-15T10:30:00Z'
        }
        response = self.client.post('/api/ia/detections/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('incident_id', response.data)
        self.assertIn('alert_id', response.data)
        
        # Vérifier que l'incident a été créé
        self.assertEqual(Incident.objects.count(), 1)
        
        # Vérifier que l'alerte a été créée
        self.assertEqual(Alert.objects.count(), 1)
        
        # Vérifier le niveau d'alerte (confiance > 0.9 = high)
        alert = Alert.objects.first()
        self.assertEqual(alert.alert_level, "high")
    
    def test_receive_ia_detection_missing_fields(self):
        """Test avec champs manquants"""
        data = {
            'camera_id': self.camera.id,
            'detection_type': 'motion'
        }
        response = self.client.post('/api/ia/detections/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_receive_ia_detection_invalid_camera(self):
        """Test avec un ID de caméra invalide"""
        data = {
            'camera_id': 999,
            'detection_type': 'motion',
            'confidence': 0.8,
            'description': 'Test'
        }
        response = self.client.post('/api/ia/detections/', data)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
    
    def test_receive_ia_detection_with_different_confidence_levels(self):
        """Test avec différents niveaux de confiance"""
        test_cases = [
            (0.95, "high"),
            (0.8, "medium"),
            (0.6, "low")
        ]
        
        for confidence, expected_level in test_cases:
            with self.subTest(confidence=confidence):
                data = {
                    'camera_id': self.camera.id,
                    'detection_type': 'intrusion',
                    'confidence': confidence,
                    'description': 'Test'
                }
                response = self.client.post('/api/ia/detections/', data)
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                
                alert = Alert.objects.filter(
                    incident__camera=self.camera
                ).latest('created_at')
                self.assertEqual(alert.alert_level, expected_level)


class MilestoneWebhookTests(TestCase):
    """Tests pour le webhook de synchronisation Milestone"""
    
    def setUp(self):
        """Configuration initiale"""
        self.client = APIClient()
    
    def test_sync_milestone_cameras(self):
        """Test de synchronisation des caméras Milestone"""
        data = {
            'cameras': [
                {
                    'name': 'Caméra Milestone 1',
                    'ip_address': '192.168.1.100',
                    'location': 'Parking',
                    'status': 'active'
                },
                {
                    'name': 'Caméra Milestone 2',
                    'ip_address': '192.168.1.101',
                    'location': 'Entrée',
                    'status': 'active'
                }
            ]
        }
        
        response = self.client.post('/api/milestone/cameras/sync/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Camera.objects.count(), 2)
        self.assertEqual(response.data['created'], 2)
        self.assertEqual(response.data['updated'], 0)
    
    def test_sync_milestone_update_existing(self):
        """Test de mise à jour de caméras existantes"""
        # Créer une caméra existante
        Camera.objects.create(
            name="Ancien Nom",
            ip_address="192.168.1.100",
            location="Ancien lieu",
            status="inactive"
        )
        
        data = {
            'cameras': [
                {
                    'name': 'Nouveau Nom',
                    'ip_address': '192.168.1.100',  # Même IP
                    'location': 'Nouveau lieu',
                    'status': 'active'
                }
            ]
        }
        
        response = self.client.post('/api/milestone/cameras/sync/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Camera.objects.count(), 1)
        self.assertEqual(response.data['created'], 0)
        self.assertEqual(response.data['updated'], 1)
        
        # Vérifier que la caméra a été mise à jour
        camera = Camera.objects.get(ip_address='192.168.1.100')
        self.assertEqual(camera.name, "Nouveau Nom")
        self.assertEqual(camera.location, "Nouveau lieu")
        self.assertEqual(camera.status, "active")
    
    def test_sync_milestone_missing_cameras_field(self):
        """Test avec champ 'cameras' manquant"""
        data = {}
        response = self.client.post('/api/milestone/cameras/sync/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_sync_milestone_invalid_cameras_format(self):
        """Test avec format de caméras invalide"""
        data = {'cameras': 'not a list'}
        response = self.client.post('/api/milestone/cameras/sync/', data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


# =========================================
# TESTS D'INTÉGRATION
# =========================================

class IntegrationTests(TestCase):
    """Tests d'intégration complets"""
    
    def setUp(self):
        """Configuration initiale"""
        self.client = APIClient()
        self.camera = Camera.objects.create(
            name="Caméra Intégration",
            ip_address="192.168.1.200",
            location="Test Intégration",
            status="active"
        )
    
    def test_complete_flow_camera_to_alert(self):
        """Test du flux complet : Caméra -> Incident -> Alerte"""
        # 1. Créer un incident
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="fire",
            description="Début d'incendie détecté"
        )
        self.assertEqual(Incident.objects.count(), 1)
        
        # 2. Créer une alerte
        alert = Alert.objects.create(
            incident=incident,
            alert_level="critical",
            message="Incendie détecté - Alerte critique"
        )
        self.assertEqual(Alert.objects.count(), 1)
        
        # 3. Vérifier les relations
        self.assertEqual(alert.incident, incident)
        self.assertEqual(incident.camera, self.camera)
        
        # 4. Vérifier via API
        response = self.client.get(f'/api/alerts/{alert.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['alert_level'], "critical")
    
    def test_camera_cascade_deletion(self):
        """Test que la suppression d'une caméra supprime ses incidents et alertes"""
        # Créer un incident et une alerte
        incident = Incident.objects.create(
            camera=self.camera,
            incident_type="intrusion",
            description="Test"
        )
        alert = Alert.objects.create(
            incident=incident,
            alert_level="high",
            message="Test"
        )
        
        # Supprimer la caméra
        self.camera.delete()
        
        # Vérifier que tout a été supprimé en cascade
        self.assertEqual(Camera.objects.count(), 0)
        self.assertEqual(Incident.objects.count(), 0)
        self.assertEqual(Alert.objects.count(), 0)
