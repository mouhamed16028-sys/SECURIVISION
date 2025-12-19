"""
Script pour analyser toutes les sévérités définies dans le projet
"""
import os
import sys
import re

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

print("=" * 70)
print("ANALYSE DES SEVERITES DANS LE PROJET")
print("=" * 70)

# Fichiers à analyser
files_to_check = [
    'backend/intelligence_engine.py',
    'api/security_intelligence_engine.py',
    'api/models.py',
    'api/yolo_service.py',
]

severity_definitions = {}

for file_path in files_to_check:
    full_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), file_path)
    if not os.path.exists(full_path):
        continue
    
    print(f"\n📄 {file_path}")
    print("-" * 70)
    
    with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
        lines = content.split('\n')
        
        # Chercher les définitions de sévérité
        for i, line in enumerate(lines, 1):
            # Chercher 'severity': 'VALUE'
            if "'severity':" in line or '"severity":' in line:
                # Extraire la valeur
                match = re.search(r"['\"]severity['\"]:\s*['\"]([A-Z]+)['\"]", line)
                if match:
                    severity = match.group(1)
                    context = lines[max(0, i-2):min(len(lines), i+2)]
                    print(f"  Ligne {i}: severity = '{severity}'")
                    if 'ACCES_HORS_HEURES' in '\n'.join(context):
                        print(f"    ⚠️  CONTEXTE: ACCES_HORS_HEURES")
                    if 'INTRUSION_CRITIQUE' in '\n'.join(context):
                        print(f"    ⚠️  CONTEXTE: INTRUSION_CRITIQUE")
                    if 'INTRUSION_ZONE_PRIVEE' in '\n'.join(context):
                        print(f"    ⚠️  CONTEXTE: INTRUSION_ZONE_PRIVEE")
            
            # Chercher severity_mapping
            if 'severity_mapping' in line or 'severity_map' in line:
                print(f"  Ligne {i}: Mapping de sévérité trouvé")
                # Afficher les lignes suivantes du mapping
                for j in range(i, min(len(lines), i+10)):
                    if '}' in lines[j] and j > i:
                        break
                    if ':' in lines[j] or '}' in lines[j]:
                        print(f"    {lines[j].strip()}")

print("\n" + "=" * 70)
print("RÉSUMÉ")
print("=" * 70)

# Vérifier les sévérités pour ACCES_HORS_HEURES
print("\n✅ Sévérité attendue pour ACCES_HORS_HEURES: MEDIUM")
print("✅ Sévérité attendue pour INTRUSION_CRITIQUE: CRITICAL")
print("✅ Sévérité attendue pour INTRUSION_ZONE_PRIVEE: HIGH")







