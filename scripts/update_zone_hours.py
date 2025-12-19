"""
Script pour modifier les plages horaires des zones principale et privée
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
print("MODIFICATION DES PLAGES HORAIRES")
print("=" * 70)

# Afficher la configuration actuelle
print("\n📋 CONFIGURATION ACTUELLE:")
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

# Demander si l'utilisateur veut modifier
print("\n" + "=" * 70)
print("MODIFICATION")
print("=" * 70)

modify = input("\nVoulez-vous modifier les plages horaires? (o/n): ").strip().lower()
if modify != 'o' and modify != 'oui':
    print("Modification annulée.")
    sys.exit(0)

# Zone principale
print("\n🏢 ZONE PRINCIPALE (heures critiques)")
print("   Les incidents sont créés pendant ces heures")
modify_main = input(f"   Modifier? (o/n) [actuel: {main_start}h-{main_end}h]: ").strip().lower()
if modify_main == 'o' or modify_main == 'oui':
    try:
        new_main_start = int(input(f"   Heure de début [actuel: {main_start}h]: ") or main_start)
        new_main_end = int(input(f"   Heure de fin [actuel: {main_end}h]: ") or main_end)
        
        if not (0 <= new_main_start <= 23 and 0 <= new_main_end <= 23):
            print("   ❌ Erreur: Les heures doivent être entre 0 et 23")
        else:
            SystemConfig.set_config('private_zone_main_hours_start', new_main_start, 'integer', 
                                   'Heure de début des heures critiques pour zone principale')
            SystemConfig.set_config('private_zone_main_hours_end', new_main_end, 'integer', 
                                   'Heure de fin des heures critiques pour zone principale')
            print(f"   ✅ Zone principale mise à jour: {new_main_start}h-{new_main_end}h")
    except ValueError:
        print("   ❌ Erreur: Veuillez entrer des nombres valides")

# Zone privée
print("\n🔒 ZONE PRIVÉE (heures d'accès autorisées)")
print("   Accès autorisé pendant ces heures")
modify_private = input(f"   Modifier? (o/n) [actuel: {private_start}h-{private_end}h]: ").strip().lower()
if modify_private == 'o' or modify_private == 'oui':
    try:
        new_private_start = int(input(f"   Heure de début [actuel: {private_start}h]: ") or private_start)
        new_private_end = int(input(f"   Heure de fin [actuel: {private_end}h]: ") or private_end)
        
        if not (0 <= new_private_start <= 23 and 0 <= new_private_end <= 23):
            print("   ❌ Erreur: Les heures doivent être entre 0 et 23")
        else:
            SystemConfig.set_config('private_zone_hours_start', new_private_start, 'integer', 
                                   'Heure de début des heures d\'accès autorisées pour zone privée')
            SystemConfig.set_config('private_zone_hours_end', new_private_end, 'integer', 
                                   'Heure de fin des heures d\'accès autorisées pour zone privée')
            print(f"   ✅ Zone privée mise à jour: {new_private_start}h-{new_private_end}h")
    except ValueError:
        print("   ❌ Erreur: Veuillez entrer des nombres valides")

# Afficher la configuration finale
print("\n" + "=" * 70)
print("📋 CONFIGURATION FINALE")
print("=" * 70)

final_main_start = SystemConfig.get_config('private_zone_main_hours_start', 22)
final_main_end = SystemConfig.get_config('private_zone_main_hours_end', 6)
final_private_start = SystemConfig.get_config('private_zone_hours_start', 8)
final_private_end = SystemConfig.get_config('private_zone_hours_end', 18)

print(f"\n🏢 Zone Principale: {final_main_start}h-{final_main_end}h")
print(f"🔒 Zone Privée: {final_private_start}h-{final_private_end}h")

print("\n" + "=" * 70)
print("ℹ️  IMPORTANT")
print("=" * 70)
print("Les heures sont rechargées dynamiquement depuis SystemConfig.")
print("Vous n'avez PAS besoin de redémarrer le serveur.")
print("Les changements sont pris en compte immédiatement.")
print("=" * 70)







