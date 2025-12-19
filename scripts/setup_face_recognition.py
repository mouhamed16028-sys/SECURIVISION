#!/usr/bin/env python3
"""
Script d'installation pour la reconnaissance faciale SECURIVISION
"""
import os
import sys
import subprocess
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def install_requirements():
    """Installe les dépendances"""
    logger.info("Installation des dépendances...")
    
    requirements = [
        'insightface==0.7.3',
        'opencv-python==4.8.1.78',
        'numpy==1.24.3',
        'mtcnn==0.1.1',
    ]
    
    for req in requirements:
        try:
            logger.info(f"Installation de {req}...")
            subprocess.run([sys.executable, '-m', 'pip', 'install', req], check=True)
            logger.info(f"✅ {req} installé")
        except subprocess.CalledProcessError as e:
            logger.error(f"❌ Erreur installation {req}: {e}")
    
    logger.info("Dépendances installées")


def download_models():
    """Télécharge les modèles InsightFace"""
    logger.info("Téléchargement des modèles InsightFace...")
    
    try:
        import insightface
        from insightface.app import FaceAnalysis
        
        # Télécharger le modèle buffalo_l (recommandé)
        logger.info("Téléchargement du modèle buffalo_l...")
        app = FaceAnalysis(name='buffalo_l')
        app.prepare(ctx_id=-1)  # CPU
        
        logger.info("✅ Modèles InsightFace téléchargés avec succès")
        
        # Vérifier les fichiers
        model_dir = os.path.expanduser('~/.insightface/models/')
        if os.path.exists(model_dir):
            logger.info(f"Modèles sauvegardés dans: {model_dir}")
            # Lister les fichiers
            for root, dirs, files in os.walk(model_dir):
                for file in files:
                    logger.info(f"  - {os.path.join(root, file)}")
            
    except Exception as e:
        logger.error(f"❌ Erreur téléchargement modèles: {e}")
        logger.error("Vous pouvez télécharger manuellement les modèles depuis:")
        logger.error("https://github.com/deepinsight/insightface")


def create_directories():
    """Crée les répertoires nécessaires"""
    directories = [
        'models',
        'data/faces',
        'media/face_samples',
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        logger.info(f"✅ Répertoire créé: {directory}")


def test_installation():
    """Teste l'installation"""
    logger.info("Test de l'installation...")
    
    try:
        # Tester InsightFace
        import insightface
        from insightface.app import FaceAnalysis
        
        logger.info("Test InsightFace...")
        app = FaceAnalysis(name='buffalo_l')
        app.prepare(ctx_id=-1)  # CPU
        
        logger.info("✅ InsightFace fonctionnel")
        
        # Tester OpenCV
        import cv2
        logger.info(f"✅ OpenCV version: {cv2.__version__}")
        
        # Tester MTCNN
        from mtcnn import MTCNN
        detector = MTCNN()
        logger.info("✅ MTCNN fonctionnel")
        
        # Tester numpy
        import numpy as np
        logger.info(f"✅ NumPy version: {np.__version__}")
        
        logger.info("🎉 Installation réussie!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erreur test: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    print("=" * 60)
    print("Installation Reconnaissance Faciale SECURIVISION")
    print("=" * 60)
    
    # Créer répertoires
    create_directories()
    
    # Installer dépendances
    install_requirements()
    
    # Télécharger modèles
    download_models()
    
    # Tester
    success = test_installation()
    
    print("\n" + "=" * 60)
    if success:
        print("📋 Prochaines étapes:")
        print("1. Créer des personnes autorisées dans l'admin Django")
        print("2. Capturer des échantillons de visages:")
        print("   python scripts/register_faces.py --name 'John Doe' --employee-id 'EMP001' --samples 5")
        print("3. Tester avec l'API: GET /api/face-test/")
        print("4. Démarrer la surveillance avec reconnaissance faciale")
        print("\n✅ Installation terminée avec succès!")
    else:
        print("❌ Installation échouée")
        print("Vérifiez les erreurs ci-dessus")
        sys.exit(1)






