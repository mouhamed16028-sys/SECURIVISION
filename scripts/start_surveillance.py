#!/usr/bin/env python3
"""
Script pour démarrer la surveillance en temps réel et créer des incidents
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

import cv2
import numpy as np
import time
import threading
from datetime import datetime
from django.utils import timezone
from cameras.models import Camera
from backend.intelligence_engine import security_intelligence_engine

# Import YOLO et modèles
try:
    from api.yolo_service import yolo_service
    from api.models import Incident, AIDetection
    YOLO_AVAILABLE = True
    MODELS_AVAILABLE = True
except ImportError as e:
    print(f"[ERREUR] Import impossible: {e}")
    YOLO_AVAILABLE = False
    MODELS_AVAILABLE = False

class SurveillanceService:
    """Service de surveillance en temps réel"""
    
    def __init__(self):
        self.running = False
        self.cameras = []
        self.incident_count = 0
        self.detection_count = 0
        
    def start(self, camera_index=0, duration_minutes=None):
        """Démarre la surveillance"""
        print("=" * 60)
        print("DEMARRAGE SURVEILLANCE EN TEMPS REEL")
        print("=" * 60)
        
        if not YOLO_AVAILABLE or yolo_service is None:
            print("[ERREUR] Service YOLO non disponible")
            print("Installez avec: pip install ultralytics")
            return
        
        if not yolo_service.is_available():
            print("[ERREUR] Modele YOLO non charge")
            return
        
        # Récupérer les caméras actives
        self.cameras = list(Camera.objects.filter(is_active=True))
        if not self.cameras:
            print("[ERREUR] Aucune camera active")
            return
        
        print(f"[OK] {len(self.cameras)} camera(s) active(s)")
        for cam in self.cameras:
            print(f"  - {cam.name} ({cam.location})")
        
        # Ouvrir la webcam
        cap = cv2.VideoCapture(camera_index)
        if not cap.isOpened():
            print(f"[ERREUR] Impossible d'ouvrir la camera USB {camera_index}")
            return
        
        print(f"\n[OK] Camera USB {camera_index} ouverte")
        print("[INFO] Surveillance en cours...")
        print("[INFO] Appuyez sur 'q' pour arreter\n")
        
        self.running = True
        start_time = time.time()
        frame_count = 0
        last_incident_time = 0
        
        try:
            while self.running:
                ret, frame = cap.read()
                if not ret:
                    print("[WARNING] Echec capture frame")
                    time.sleep(0.1)
                    continue
                
                frame_count += 1
                
                # Utiliser la première caméra pour le test
                camera = self.cameras[0]
                detections = []
                
                # Analyser toutes les 10 frames (pour performance)
                if frame_count % 10 == 0:
                    # Convertir frame en bytes pour YOLO
                    _, buffer = cv2.imencode('.jpg', frame)
                    image_bytes = buffer.tobytes()
                    
                    # Analyser avec YOLO
                    detections = yolo_service.analyze_frame(
                        image_data=image_bytes,
                        camera_id=camera.id,
                        min_confidence=0.5
                    )
                    
                    # Traiter chaque détection de personne
                    for detection in detections:
                        if detection.get('type', '').lower() == 'person':
                            self.detection_count += 1
                            
                            # Créer la détection YOLO pour l'intelligence engine
                            yolo_detection = {
                                'type': 'person',
                                'confidence': detection.get('confidence', 0.5),
                                'bbox': detection.get('bbox', [])
                            }
                            
                            # Traiter avec l'intelligence engine
                            incident = security_intelligence_engine.process_detection(
                                yolo_detection=yolo_detection,
                                camera=camera,
                                timestamp=datetime.now(),
                                yolo_frame=frame
                            )
                            
                            if incident:
                                # Créer l'incident dans la base de données
                                self._create_incident_in_db(incident, camera, frame)
                                
                                # Éviter les incidents trop fréquents (1 par minute max)
                                current_time = time.time()
                                if current_time - last_incident_time > 60:
                                    self.incident_count += 1
                                    last_incident_time = current_time
                                    
                                    print(f"[ALERTE] INCIDENT #{self.incident_count} cree!")
                                    print(f"  Type: {incident.get('incident_type', 'N/A')}")
                                    print(f"  Severite: {incident.get('severity', 'N/A')}")
                                    print(f"  Camera: {camera.name}")
                                    print(f"  Zone: {camera.location}")
                                    print()
                
                # Afficher le frame avec stats
                display = frame.copy()
                
                # Dessiner les détections
                for detection in detections:
                    if detection.get('type') == 'person':
                        bbox = detection.get('bbox', [])
                        if len(bbox) == 4:
                            x1, y1, x2, y2 = map(int, bbox)
                            cv2.rectangle(display, (x1, y1), (x2, y2), (0, 0, 255), 2)
                            cv2.putText(display, f"Person {detection.get('confidence', 0):.2f}",
                                      (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)
                
                # Stats
                elapsed = int(time.time() - start_time)
                cv2.putText(display, f"Detections: {self.detection_count} | Incidents: {self.incident_count} | Temps: {elapsed}s",
                          (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                cv2.putText(display, f"Camera: {camera.name} | Zone: {camera.get_zone_type()}",
                          (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
                
                cv2.imshow("Surveillance en Temps Reel - Appuyez sur 'q' pour quitter", display)
                
                # Vérifier durée
                if duration_minutes and (time.time() - start_time) > (duration_minutes * 60):
                    print(f"\n[INFO] Duree de {duration_minutes} minutes atteinte")
                    break
                
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("\n[INFO] Arret demande par l'utilisateur")
                    break
        
        finally:
            cap.release()
            cv2.destroyAllWindows()
            self.running = False
        
        # Résumé
        elapsed = int(time.time() - start_time)
        print("\n" + "=" * 60)
        print("RESUME DE LA SURVEILLANCE")
        print("=" * 60)
        print(f"Duree: {elapsed} secondes")
        print(f"Frames traites: {frame_count}")
        print(f"Detections personnes: {self.detection_count}")
        print(f"Incidents crees: {self.incident_count}")
        print("=" * 60)
    
    def _create_incident_in_db(self, incident_data, camera, frame):
        """Crée l'incident dans la base de données"""
        if not MODELS_AVAILABLE:
            return None
        
        try:
            # Mapper la sévérité
            severity_map = {
                'LOW': 'low',
                'MEDIUM': 'medium',
                'HIGH': 'high',
                'CRITICAL': 'critical'
            }
            
            incident = Incident.objects.create(
                camera=camera,
                incident_type=incident_data.get('incident_type', 'UNKNOWN'),
                description=incident_data.get('reason', 'Incident detecte'),
                severity=severity_map.get(incident_data.get('severity', 'MEDIUM'), 'medium'),
                timestamp=timezone.now(),
                status='detected'
            )
            
            return incident
            
        except Exception as e:
            print(f"[ERREUR] Impossible de creer l'incident: {e}")
            return None

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Demarrer la surveillance en temps reel')
    parser.add_argument('--camera', type=int, default=0, help='Index de la camera USB (defaut: 0)')
    parser.add_argument('--duration', type=int, help='Duree en minutes (optionnel)')
    
    args = parser.parse_args()
    
    service = SurveillanceService()
    
    try:
        service.start(camera_index=args.camera, duration_minutes=args.duration)
    except KeyboardInterrupt:
        print("\n\n[INFO] Surveillance interrompue")
    except Exception as e:
        print(f"\n[ERREUR] Erreur: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

