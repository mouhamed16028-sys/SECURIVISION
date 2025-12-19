#!/usr/bin/env python3
"""
Script de diagnostic pour identifier pourquoi aucun incident n'est créé
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

import cv2
import numpy as np
from datetime import datetime
from cameras.models import Camera
from backend.intelligence_engine import security_intelligence_engine
from backend.insightface_service import get_insightface_service

# Import des modèles API
try:
    from api.models import Incident, AIDetection
    MODELS_AVAILABLE = True
except ImportError:
    MODELS_AVAILABLE = False

class SurveillanceDiagnostic:
    """Diagnostic du système de surveillance"""
    
    def __init__(self):
        self.issues = []
        self.warnings = []
        self.info = []
    
    def run_full_diagnostic(self):
        """Exécute un diagnostic complet"""
        print("=" * 60)
        print("DIAGNOSTIC SYSTEME DE SURVEILLANCE")
        print("=" * 60)
        
        # 1. Vérifier les caméras
        print("\n1. Verification des cameras...")
        self.check_cameras()
        
        # 2. Vérifier le service YOLO
        print("\n2. Verification service YOLO...")
        self.check_yolo_service()
        
        # 3. Vérifier l'intelligence engine
        print("\n3. Verification Intelligence Engine...")
        self.check_intelligence_engine()
        
        # 4. Vérifier la reconnaissance faciale
        print("\n4. Verification reconnaissance faciale...")
        self.check_face_recognition()
        
        # 5. Test de détection manuel
        print("\n5. Test de detection manuel...")
        self.test_manual_detection()
        
        # 6. Vérifier les incidents existants
        print("\n6. Verification incidents...")
        self.check_incidents()
        
        # 7. Résumé et recommandations
        print("\n7. Resume et recommandations...")
        self.print_summary()
    
    def check_cameras(self):
        """Vérifie la configuration des caméras"""
        try:
            cameras = Camera.objects.all()
            
            if not cameras.exists():
                self.issues.append("[ERREUR] Aucune camera configuree dans la base de donnees")
                print("  [ERREUR] Aucune camera trouvee")
                return
            
            print(f"  [OK] {cameras.count()} camera(s) trouvee(s)")
            
            active_cameras = cameras.filter(is_active=True)
            print(f"  [INFO] Cameras actives: {active_cameras.count()}")
            
            for cam in cameras:
                status = "[OK]" if cam.is_active else "[INACTIF]"
                zone = cam.get_zone_type()
                print(f"    {status} {cam.name}")
                print(f"      - Location: {cam.location}")
                print(f"      - Zone: {zone}")
                print(f"      - Active: {cam.is_active}")
                print(f"      - IP/USB: {cam.ip_address if cam.ip_address else cam.usb_port}")
                
                if not cam.is_active:
                    self.warnings.append(f"[WARNING] Camera '{cam.name}' est inactive")
            
            # Vérifier l'accès aux caméras USB
            print("\n  Test acces cameras USB...")
            self.test_usb_cameras()
            
        except Exception as e:
            self.issues.append(f"❌ Erreur vérification caméras: {e}")
            print(f"  ❌ Erreur: {e}")
    
    def test_usb_cameras(self):
        """Teste l'accès aux caméras USB"""
        try:
            # Tester les indices de caméra courants
            for i in range(3):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    ret, frame = cap.read()
                    if ret:
                        print(f"    [OK] Camera USB {i} accessible ({frame.shape[1]}x{frame.shape[0]})")
                        self.info.append(f"Camera USB {i} disponible")
                    else:
                        print(f"    [WARNING] Camera USB {i} ouverte mais ne capture pas")
                    cap.release()
                else:
                    print(f"    [ERREUR] Camera USB {i} non accessible")
        except Exception as e:
            print(f"    ⚠️ Erreur test caméras USB: {e}")
    
    def check_yolo_service(self):
        """Vérifie le service YOLO"""
        try:
            from api.yolo_service import yolo_service
            
            if yolo_service is None:
                self.issues.append("[ERREUR] Service YOLO non initialise")
                print("  [ERREUR] Service YOLO non disponible")
                return
            
            # Vérifier si le modèle est chargé
            if hasattr(yolo_service, 'model'):
                if yolo_service.model is None:
                    self.issues.append("[ERREUR] Modele YOLO non charge")
                    print("  [ERREUR] Modele YOLO non charge")
                else:
                    print("  [OK] Modele YOLO charge")
                    self.info.append("Modele YOLO disponible")
            else:
                print("  [WARNING] Service YOLO disponible mais structure inconnue")
            
            # Test rapide de détection
            print("  Test detection YOLO...")
            cap = cv2.VideoCapture(0)
            if cap.isOpened():
                ret, frame = cap.read()
                cap.release()
                
                if ret:
                    try:
                        # Tester une détection
                        # Convertir frame en bytes pour YOLO
                        _, buffer = cv2.imencode('.jpg', frame)
                        image_bytes = buffer.tobytes()
                        detections = yolo_service.analyze_frame(image_bytes, camera_id=1, min_confidence=0.5)
                        if detections:
                            print(f"    [OK] YOLO fonctionne: {len(detections)} detection(s)")
                            self.info.append(f"YOLO detecte {len(detections)} objets")
                        else:
                            print("    [WARNING] YOLO fonctionne mais aucune detection")
                    except Exception as e:
                        self.issues.append(f"[ERREUR] Erreur detection YOLO: {e}")
                        print(f"    [ERREUR] Erreur: {e}")
                else:
                    print("    [WARNING] Impossible de capturer une image pour test")
            else:
                print("    [WARNING] Webcam non disponible pour test")
                
        except ImportError:
            self.issues.append("[ERREUR] Module yolo_service non trouve")
            print("  [ERREUR] Module yolo_service non trouve")
        except Exception as e:
            self.issues.append(f"[ERREUR] Erreur verification YOLO: {e}")
            print(f"  [ERREUR] Erreur: {e}")
    
    def check_intelligence_engine(self):
        """Vérifie l'intelligence engine"""
        try:
            if security_intelligence_engine is None:
                self.issues.append("❌ Intelligence Engine non initialisé")
                print("  ❌ Intelligence Engine non disponible")
                return
            
            print("  ✅ Intelligence Engine disponible")
            
            # Vérifier BusinessRules
            if hasattr(security_intelligence_engine, 'business_rules'):
                br = security_intelligence_engine.business_rules
                print(f"    - Seuil confiance: {br.min_confidence}")
                print(f"    - Seuil reconnaissance: {br.face_recognition_threshold}")
                
                # Vérifier les services faciaux
                if hasattr(br, 'use_insightface'):
                    print(f"    - InsightFace: {'✅' if br.use_insightface else '❌'}")
                if hasattr(br, 'face_detector'):
                    print(f"    - Face Detector: {'✅' if br.face_detector else '❌'}")
            
            self.info.append("Intelligence Engine opérationnel")
            
        except Exception as e:
            self.issues.append(f"❌ Erreur vérification Intelligence Engine: {e}")
            print(f"  ❌ Erreur: {e}")
    
    def check_face_recognition(self):
        """Vérifie la reconnaissance faciale"""
        try:
            service = get_insightface_service()
            
            if service.app is None:
                self.warnings.append("⚠️ InsightFace non disponible (fallback MTCNN)")
                print("  ⚠️ InsightFace non disponible")
            else:
                print("  ✅ InsightFace disponible")
                self.info.append("InsightFace opérationnel")
            
            # Vérifier les personnes autorisées
            from cameras.models import AuthorizedPerson, FaceEncoding
            persons = AuthorizedPerson.objects.filter(is_active=True)
            encodings = FaceEncoding.objects.all()
            
            print(f"    - Personnes autorisées: {persons.count()}")
            print(f"    - Encodages faciaux: {encodings.count()}")
            
            if persons.count() == 0:
                self.warnings.append("⚠️ Aucune personne autorisée enregistrée")
            
        except Exception as e:
            self.warnings.append(f"⚠️ Erreur vérification reconnaissance: {e}")
            print(f"  ⚠️ Erreur: {e}")
    
    def test_manual_detection(self):
        """Teste une détection manuelle"""
        try:
            print("  Capture d'une image de test...")
            
            # Capturer une image
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                self.issues.append("[ERREUR] Impossible d'acceder a la webcam pour test")
                print("    [ERREUR] Webcam non accessible")
                return
            
            ret, frame = cap.read()
            cap.release()
            
            if not ret:
                self.issues.append("[ERREUR] Impossible de capturer une image")
                print("    [ERREUR] Echec capture")
                return
            
            print(f"    [OK] Image capturee: {frame.shape[1]}x{frame.shape[0]}")
            
            # Récupérer une caméra active
            camera = Camera.objects.filter(is_active=True).first()
            if not camera:
                self.issues.append("[ERREUR] Aucune camera active pour test")
                print("    [ERREUR] Aucune camera active")
                return
            
            print(f"    [INFO] Test avec camera: {camera.name}")
            
            # Simuler une détection YOLO
            yolo_detection = {
                'type': 'person',
                'confidence': 0.85,
                'bbox': [100, 100, 300, 400]
            }
            
            print("    [INFO] Traitement de la detection...")
            
            # Traiter avec l'intelligence engine
            result = security_intelligence_engine.process_detection(
                yolo_detection=yolo_detection,
                camera=camera,
                timestamp=datetime.now(),
                yolo_frame=frame
            )
            
            if result:
                print(f"    [OK] Incident cree: {result.get('incident_type', 'N/A')}")
                print(f"       Severite: {result.get('severity', 'N/A')}")
                self.info.append("Pipeline de detection fonctionnel")
            else:
                print("    [WARNING] Aucun incident cree (peut etre normal selon contexte)")
                self.warnings.append("[WARNING] Aucun incident cree lors du test manuel")
            
        except Exception as e:
            self.issues.append(f"[ERREUR] Erreur test manuel: {e}")
            print(f"    [ERREUR] Erreur: {e}")
            import traceback
            traceback.print_exc()
    
    def check_incidents(self):
        """Vérifie les incidents existants"""
        try:
            if not MODELS_AVAILABLE:
                print("  [WARNING] Modeles API non disponibles")
                return
            
            # Compter les incidents
            total = Incident.objects.count()
            recent = Incident.objects.filter(
                timestamp__gte=datetime.now().replace(hour=0, minute=0, second=0)
            ).count()
            
            print(f"  [INFO] Incidents totaux: {total}")
            print(f"  [INFO] Incidents aujourd'hui: {recent}")
            
            if recent == 0:
                self.warnings.append("[WARNING] Aucun incident cree aujourd'hui")
            
            # Vérifier les détections AI
            detections = AIDetection.objects.count()
            print(f"  [INFO] Detections AI: {detections}")
            
        except Exception as e:
            print(f"  [WARNING] Erreur: {e}")
    
    def print_summary(self):
        """Affiche le résumé et les recommandations"""
        print("\n" + "=" * 60)
        print("RESUME DU DIAGNOSTIC")
        print("=" * 60)
        
        if self.issues:
            print("\n[ERREURS] PROBLEMES CRITIQUES:")
            for issue in self.issues:
                print(f"  {issue}")
        
        if self.warnings:
            print("\n[WARNING] AVERTISSEMENTS:")
            for warning in self.warnings:
                print(f"  {warning}")
        
        if self.info:
            print("\n[INFO] INFORMATIONS:")
            for info in self.info:
                print(f"  {info}")
        
        print("\n[ACTION] RECOMMANDATIONS:")
        
        if any("camera" in issue.lower() for issue in self.issues):
            print("  1. Verifiez que les cameras sont bien connectees")
            print("  2. Activez les cameras dans l'admin Django")
            print("  3. Verifiez les ports USB ou les adresses IP")
        
        if any("yolo" in issue.lower() for issue in self.issues):
            print("  1. Verifiez que YOLO est installe: pip install ultralytics")
            print("  2. Verifiez que le modele YOLO est telecharge")
            print("  3. Testez avec: python -c 'from ultralytics import YOLO; YOLO(\"yolov8n.pt\")'")
        
        if any("intelligence" in issue.lower() for issue in self.issues):
            print("  1. Verifiez les imports dans intelligence_engine.py")
            print("  2. Verifiez que tous les services sont initialises")
        
        if not self.issues and not self.warnings:
            print("  [OK] Systeme semble fonctionnel")
            print("  [INFO] Verifiez que le service de surveillance est en cours d'execution")
            print("  [INFO] Verifiez les logs pour voir si des detections sont traitees")
        
        print("\n[ACTION] POUR ACTIVER LA SURVEILLANCE:")
        print("  1. Demarrez le serveur Django: python manage.py runserver")
        print("  2. Activez le service de surveillance (si disponible)")
        print("  3. Verifiez que les cameras sont actives dans l'admin")
        print("  4. Testez avec: python scripts/test_live_detection.py")
        print("  5. Ou envoyez des frames via l'API: POST /api/yolo/analyze/")
        print("=" * 60)

def main():
    diagnostic = SurveillanceDiagnostic()
    
    try:
        diagnostic.run_full_diagnostic()
    except KeyboardInterrupt:
        print("\n\n[INFO] Diagnostic interrompu")
    except Exception as e:
        print(f"\n[ERREUR] Erreur fatale: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

