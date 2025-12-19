"""
Script pour initialiser les configurations de la zone privée
"""
import os
import sys
import django
from pathlib import Path

# Fix encoding pour Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Ajouter le répertoire parent au chemin Python
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import SystemConfig

# Configurations par défaut pour la zone privée
configs = [
    {
        'key': 'private_zone_main_hours_start',
        'value': '22',
        'value_type': 'integer',
        'description': 'Heure de début des heures critiques pour la zone principale (0-23)'
    },
    {
        'key': 'private_zone_main_hours_end',
        'value': '6',
        'value_type': 'integer',
        'description': 'Heure de fin des heures critiques pour la zone principale (0-23)'
    },
    {
        'key': 'private_zone_hours_start',
        'value': '8',
        'value_type': 'integer',
        'description': 'Heure de début des heures autorisées pour la zone privée (0-23)'
    },
    {
        'key': 'private_zone_hours_end',
        'value': '18',
        'value_type': 'integer',
        'description': 'Heure de fin des heures autorisées pour la zone privée (0-23)'
    },
    {
        'key': 'private_zone_min_confidence',
        'value': '0.6',
        'value_type': 'string',
        'description': 'Seuil de confiance minimum pour les détections YOLO (0.0-1.0)'
    },
    {
        'key': 'private_zone_face_recognition_threshold',
        'value': '0.6',
        'value_type': 'string',
        'description': 'Seuil de similarité pour la reconnaissance faciale (0.0-1.0)'
    },
]

def init_configs():
    """Initialise les configurations"""
    print("Initialisation des configurations de zone privee...")
    
    created = 0
    updated = 0
    
    for config_data in configs:
        config, created_flag = SystemConfig.objects.get_or_create(
            key=config_data['key'],
            defaults={
                'value': config_data['value'],
                'value_type': config_data['value_type'],
                'description': config_data['description']
            }
        )
        
        if created_flag:
            created += 1
            print(f"  [OK] Cree: {config_data['key']} = {config_data['value']}")
        else:
            # Mettre à jour la description si elle a changé
            if config.description != config_data['description']:
                config.description = config_data['description']
                config.save()
                updated += 1
                print(f"  [UPDATE] Mis a jour: {config_data['key']}")
            else:
                print(f"  [INFO] Existant: {config_data['key']} = {config.get_value()}")
    
    print(f"\n[OK] Termine: {created} cree(s), {updated} mis a jour(s)")

if __name__ == '__main__':
    init_configs()

