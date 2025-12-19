"""
Afficher les plages horaires actuelles
"""
import os
import sys
import django

sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import SystemConfig

print("=" * 70)
print("CONFIGURATION ACTUELLE DES PLAGES HORAIRES")
print("=" * 70)

main_start = SystemConfig.get_config('private_zone_main_hours_start', 22)
main_end = SystemConfig.get_config('private_zone_main_hours_end', 6)
private_start = SystemConfig.get_config('private_zone_hours_start', 8)
private_end = SystemConfig.get_config('private_zone_hours_end', 18)

print(f"\n🏢 Zone Principale (heures critiques):")
print(f"   Début: {main_start}h")
print(f"   Fin: {main_end}h")
print(f"   → Les incidents sont créés entre {main_start}h et {main_end}h")

print(f"\n🔒 Zone Privée (heures d'accès autorisées):")
print(f"   Début: {private_start}h")
print(f"   Fin: {private_end}h")
print(f"   → Accès autorisé entre {private_start}h et {private_end}h")

print("\n" + "=" * 70)
print("Pour modifier: python scripts/update_zone_hours.py")
print("=" * 70)







