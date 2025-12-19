#!/usr/bin/env python3
"""
Script de nettoyage du projet - Supprime les fichiers en doublon et non utilisés
"""
import os
import sys
from pathlib import Path

# Fichiers à garder (essentiels)
ESSENTIAL_FILES = {
    'README.md',
    'manage.py',
    'requirements.txt',
    'db.sqlite3',
    '.gitignore',
}

# Fichiers à supprimer (doublons ou non utilisés)
FILES_TO_DELETE = [
    # Fichiers Python à la racine (devraient être dans scripts/)
    'diagnostic_test_simulator.py',
    'test_api_intrusion.py',
    'test_quick.py',
    'verifier_admin.py',
    'yolo_live_detection.py',
    
    # Guides en doublon ou obsolètes
    'GUIDE_TESTS.md',  # Remplacé par GUIDE_TESTS_PERSONNELS.md
    'GUIDE_DEPLOIEMENT.md',  # Peut être obsolète
    'CORRECTIONS_FINALES.md',  # Fichier de correction temporaire
    'CHANGELOG_v2.0.md',  # Changelog obsolète
    'LIENS_API_DASHBOARD.md',  # Peut être intégré dans README
    'DOCUMENTATION.md',  # Générique, remplacé par guides spécifiques
    'YOLO_DETECTIONS_SHARING.md',  # Technique, peut être supprimé
    
    # Fichiers de test obsolètes
    'api/test_integration.py',  # Si remplacé par tests/
    'api/test_intrusion_real.py',  # Si remplacé par tests/
    'api/tests.py',  # Générique, remplacé par tests/
]

# Dossiers à nettoyer
DIRS_TO_CLEAN = [
    '__pycache__',
    '*.pyc',
    '.pytest_cache',
]

def delete_file(filepath):
    """Supprime un fichier de manière sécurisée"""
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
            print(f"[OK] Supprime: {filepath}")
            return True
        else:
            print(f"[SKIP] Non trouve: {filepath}")
            return False
    except Exception as e:
        print(f"[ERREUR] Erreur suppression {filepath}: {e}")
        return False

def clean_pycache():
    """Nettoie les dossiers __pycache__"""
    deleted = 0
    for root, dirs, files in os.walk('.'):
        if '__pycache__' in dirs:
            pycache_path = os.path.join(root, '__pycache__')
            try:
                import shutil
                shutil.rmtree(pycache_path)
                print(f"[OK] Supprime: {pycache_path}")
                deleted += 1
            except Exception as e:
                print(f"[ERREUR] Erreur suppression {pycache_path}: {e}")
    return deleted

def main():
    """Fonction principale de nettoyage"""
    print("=" * 60)
    print("NETTOYAGE DU PROJET SECURIVISION")
    print("=" * 60)
    
    # Changer vers le répertoire du projet
    project_root = Path(__file__).parent.parent
    os.chdir(project_root)
    print(f"Repertoire: {project_root}")
    
    deleted_count = 0
    
    # 1. Supprimer les fichiers listés
    print("\n1. Suppression des fichiers en doublon/non utilisés...")
    for filepath in FILES_TO_DELETE:
        full_path = os.path.join(project_root, filepath)
        if delete_file(full_path):
            deleted_count += 1
    
    # 2. Nettoyer __pycache__
    print("\n2. Nettoyage des dossiers __pycache__...")
    pycache_count = clean_pycache()
    deleted_count += pycache_count
    
    # 3. Résumé
    print("\n" + "=" * 60)
    print("RESUME")
    print("=" * 60)
    print(f"[OK] {deleted_count} element(s) supprime(s)")
    print("\nFichiers gardes (essentiels):")
    for f in sorted(ESSENTIAL_FILES):
        if os.path.exists(f):
            print(f"  [OK] {f}")
    
    print("\nGuides gardes:")
    guides = [
        'GUIDE_ENREGISTREMENT_FACIAL.md',
        'GUIDE_ALERTES_EMAIL.md',
        'GUIDE_RAPIDE_ENREGISTREMENT_EMAIL.md',
        'GUIDE_SURVEILLANCE_AUTOMATIQUE.md',
        'GUIDE_ZONE_PRIVEE.md',
        'GUIDE_DEMARRAGE_SURVEILLANCE.md',
        'RECONNAISSANCE_FACIALE.md',
    ]
    for guide in guides:
        if os.path.exists(guide):
            print(f"  [OK] {guide}")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[INFO] Nettoyage interrompu")
    except Exception as e:
        print(f"\n[ERREUR] Erreur: {e}")
        import traceback
        traceback.print_exc()

