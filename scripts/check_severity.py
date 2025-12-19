"""
Vérifier la sévérité des incidents
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import Incident

print("=" * 70)
print("VERIFICATION SEVERITE INCIDENTS")
print("=" * 70)

# Dernier incident
incident = Incident.objects.latest('timestamp')
print(f"\nDernier incident (ID: {incident.id}):")
print(f"  Type: {incident.incident_type}")
print(f"  Severite DB: {incident.severity}")
print(f"  Description: {incident.description}")
if hasattr(incident, 'get_severity_display'):
    print(f"  Display: {incident.get_severity_display()}")

# Vérifier les incidents zone privée
print(f"\nIncidents zone privee (derniers 5):")
incidents = Incident.objects.filter(description__icontains='zone privée').order_by('-timestamp')[:5]
for i in incidents:
    print(f"  ID {i.id}: {i.severity} - {i.description[:50]}...")

# Vérifier les incidents ACCES_HORS_HEURES
print(f"\nIncidents ACCES_HORS_HEURES (derniers 5):")
incidents = Incident.objects.filter(description__icontains='hors heures').order_by('-timestamp')[:5]
for i in incidents:
    print(f"  ID {i.id}: {i.severity} - {i.description[:50]}...")







