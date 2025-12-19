"""
Vérifier l'état de la surveillance automatique
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from django.conf import settings
from api.surveillance_service import surveillance_service
from api.models import Camera, Incident, AIDetection
from django.utils import timezone
from datetime import timedelta

print("=" * 70)
print("ETAT DE LA SURVEILLANCE AUTOMATIQUE")
print("=" * 70)

# Vérifier la configuration
print(f"\n1. Configuration:")
automatic_enabled = getattr(settings, 'AUTOMATIC_SURVEILLANCE_ENABLED', False)
print(f"   AUTOMATIC_SURVEILLANCE_ENABLED: {automatic_enabled}")
camera_index = getattr(settings, 'AUTOMATIC_SURVEILLANCE_CAMERA_INDEX', 0)
print(f"   AUTOMATIC_SURVEILLANCE_CAMERA_INDEX: {camera_index}")

# Vérifier l'état de la surveillance
print(f"\n2. Etat de la surveillance:")
print(f"   Running: {surveillance_service.is_running()}")
stats = surveillance_service.get_stats()
print(f"   Detection count: {stats.get('detection_count', 0)}")
print(f"   Incident count: {stats.get('incident_count', 0)}")

# Vérifier les caméras
print(f"\n3. Cameras actives:")
cameras = Camera.objects.filter(is_active=True)
print(f"   Nombre: {cameras.count()}")
for cam in cameras:
    print(f"   - {cam.name} ({cam.location}) - Status: {cam.status}")

# Vérifier les détections récentes
print(f"\n4. Détections YOLO récentes (5 dernières minutes):")
recent_detections = AIDetection.objects.filter(
    timestamp__gte=timezone.now() - timedelta(minutes=5)
).order_by('-timestamp')
print(f"   Nombre: {recent_detections.count()}")
for det in recent_detections[:5]:
    print(f"   - {det.detection_type} ({det.confidence:.1%}) - {det.camera.name} - {det.timestamp.strftime('%H:%M:%S')}")

# Vérifier les incidents récents
print(f"\n5. Incidents récents (10 dernières minutes):")
recent_incidents = Incident.objects.filter(
    timestamp__gte=timezone.now() - timedelta(minutes=10)
).order_by('-timestamp')
print(f"   Nombre: {recent_incidents.count()}")
for inc in recent_incidents[:5]:
    print(f"   - {inc.incident_type} ({inc.severity}) - {inc.camera.name} - {inc.timestamp.strftime('%H:%M:%S')}")

print("\n" + "=" * 70)







