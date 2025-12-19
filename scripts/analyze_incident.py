"""
Script pour analyser un incident
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import Incident
from cameras.models import AccessAttempt

# Chercher les incidents pour ECAMX 2 (Zone Privée)
from api.models import Camera
camera = Camera.objects.filter(name__icontains='ECAMX 2').first()
if camera:
    incident = Incident.objects.filter(camera=camera).latest('timestamp')
    incident_id = incident.id
else:
    # Fallback: dernier incident
    incident = Incident.objects.latest('timestamp')
    incident_id = incident.id

print("=" * 70)
print(f"ANALYSE INCIDENT #{incident.id}")
print("=" * 70)
print(f"Type DB: {incident.incident_type}")
print(f"Sévérité: {incident.severity}")
print(f"Description: {incident.description}")
print(f"Heure: {incident.timestamp.hour}h")
print(f"Caméra: {incident.camera.name}")
print(f"Location: {incident.camera.location}")
print(f"is_private_zone(): {incident.camera.is_private_zone()}")
print()

# Vérifier les tentatives d'accès liées
attempts = AccessAttempt.objects.filter(incident=incident)
print(f"Tentatives d'accès liées: {attempts.count()}")
if attempts.exists():
    att = attempts.first()
    print(f"  - Résultat: {att.access_result}")
    print(f"  - Visage détecté: {att.face_detected}")
    print(f"  - Score: {att.recognition_score}")
    print(f"  - Type incident: {att.incident_type}")
else:
    print("  Aucune tentative d'accès liée")

print()
print("=" * 70)
print("ANALYSE:")
print("=" * 70)

# Analyser selon la logique
hour = incident.timestamp.hour
is_restricted = hour < 8 or hour >= 18

print(f"Heure: {hour}h")
print(f"Est restreint (hors 8h-18h): {is_restricted}")

if incident.description.startswith("Personne detectee pendant heures critiques") or "heures critiques" in incident.description.lower():
    print()
    print("PROBLEME: Description correspond a la logique ZONE PRINCIPALE")
    print("   Attendu pour Zone Privée: 'Personne non reconnue en zone privée hors heures'")
    print()
    print("Cause possible:")
    print("  - La logique zone privée n'a pas été utilisée")
    print("  - Ou face_data était None et fallback vers zone principale")
elif "zone privée" in incident.description.lower():
    print()
    print("✅ Description correspond à la logique ZONE PRIVÉE")
else:
    print()
    print("⚠️  Description ne correspond ni à zone privée ni zone principale")

