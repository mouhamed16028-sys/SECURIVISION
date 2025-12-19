"""
Mettre à jour les heures critiques de la zone principale
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import SystemConfig

print("=" * 70)
print("MISE A JOUR HEURES ZONE PRINCIPALE")
print("=" * 70)

# Configuration actuelle
current_start = SystemConfig.get_config('private_zone_main_hours_start', 22)
current_end = SystemConfig.get_config('private_zone_main_hours_end', 6)

print(f"\nConfiguration actuelle:")
print(f"  Start: {current_start}h")
print(f"  End: {current_end}h")

# Nouvelle configuration
new_start = 20
new_end = 6

print(f"\nNouvelle configuration:")
print(f"  Start: {new_start}h")
print(f"  End: {new_end}h")

# Mettre à jour
SystemConfig.set_config('private_zone_main_hours_start', new_start, 'integer', 'Heure de début des heures critiques pour zone principale')
SystemConfig.set_config('private_zone_main_hours_end', new_end, 'integer', 'Heure de fin des heures critiques pour zone principale')

print(f"\nConfiguration mise a jour!")

# Vérifier
verify_start = SystemConfig.get_config('private_zone_main_hours_start', 22)
verify_end = SystemConfig.get_config('private_zone_main_hours_end', 6)

print(f"\nVerification:")
print(f"  Start: {verify_start}h")
print(f"  End: {verify_end}h")

if verify_start == new_start and verify_end == new_end:
    print("\nOK: Configuration correctement mise a jour")
else:
    print("\nERREUR: La configuration n'a pas ete mise a jour correctement")

print("\n" + "=" * 70)
print("IMPORTANT: Redemarrez le serveur Django pour que les changements")
print("soient pris en compte (BusinessRules est initialise au demarrage)")
print("=" * 70)





