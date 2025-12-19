"""
Service d'analyse vidéo combinant YOLOv (détection) et Gemini Vision (compréhension).
YOLOv détecte les objets, Gemini Vision comprend le contexte et la scène.
"""
import logging
import base64
import io
from typing import Dict, List, Optional, Any
from datetime import datetime
from django.utils import timezone
from django.conf import settings
from PIL import Image

from .yolo_service import YOLOSecurity
from .models import Camera, AIDetection, Incident, Alert

logger = logging.getLogger(__name__)

# Import optionnel de Gemini
try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    genai = None
    logger.warning("google.generativeai non disponible. Les fonctionnalités Gemini Vision sont désactivées.")


class VideoVisionAnalyzer:
    """
    Analyseur vidéo combinant YOLOv (détection rapide) et Gemini Vision (compréhension contextuelle).
    
    Workflow:
    1. YOLOv détecte les objets dans la frame (rapide, ~100ms)
    2. Gemini Vision analyse la scène complète pour comprendre le contexte
    3. Les deux analyses sont combinées pour une compréhension complète
    """
    
    def __init__(self):
        """Initialise YOLOv et Gemini Vision"""
        # Initialiser YOLOv pour la détection
        self.yolo = YOLOSecurity()
        
        # Initialiser Gemini Vision
        self.gemini_vision = None
        self._init_gemini_vision()
    
    def _init_gemini_vision(self):
        """Initialise le modèle Gemini Vision"""
        self.gemini_vision = None
        if not GEMINI_AVAILABLE:
            logger.warning("Gemini Vision non disponible - google.generativeai non installé")
            return
        
        try:
            api_key = getattr(settings, 'GEMINI_API_KEY', None)
            if not api_key:
                logger.warning("GEMINI_API_KEY non configurée. Gemini Vision désactivé.")
                return
            
            genai.configure(api_key=api_key)
            # Utiliser gemini-pro-vision pour l'analyse d'images
            self.gemini_vision = genai.GenerativeModel('gemini-pro-vision')
            logger.info("Gemini Vision initialisé avec succès")
        except Exception as e:
            logger.error(f"Erreur initialisation Gemini Vision: {e}")
            self.gemini_vision = None
    
    def analyze_video_frame(self, 
                           image_data: bytes,
                           camera_id: int,
                           use_gemini: bool = True) -> Dict[str, Any]:
        """
        Analyse une frame vidéo avec YOLOv + Gemini Vision.
        
        Args:
            image_data: Données de l'image (bytes)
            camera_id: ID de la caméra
            use_gemini: Utiliser Gemini Vision pour l'analyse contextuelle
        
        Returns:
            Dictionnaire avec:
            - yolo_detections: Détections YOLOv
            - gemini_vision_analysis: Analyse contextuelle Gemini Vision
            - combined_analysis: Analyse combinée
            - processing_time: Temps de traitement
        """
        result = {
            "yolo_detections": [],
            "gemini_vision_analysis": None,
            "combined_analysis": {},
            "timestamp": timezone.now().isoformat(),
            "camera_id": camera_id,
            "processing_time": {}
        }
        
        import time
        start_time = time.time()
        
        # Étape 1: Détection YOLOv (toujours exécutée)
        try:
            yolo_start = time.time()
            yolo_detections = self.yolo.analyze_frame(image_data, camera_id)
            yolo_time = time.time() - yolo_start
            
            result["yolo_detections"] = yolo_detections
            result["processing_time"]["yolo"] = f"{yolo_time*1000:.2f}ms"
            
            logger.info(f"YOLOv: {len(yolo_detections)} détection(s) en {yolo_time*1000:.2f}ms")
        except Exception as e:
            logger.error(f"Erreur détection YOLOv: {e}")
            result["yolo_error"] = str(e)
        
        # Étape 2: Analyse Gemini Vision (compréhension contextuelle)
        if use_gemini and self.gemini_vision:
            try:
                gemini_start = time.time()
                
                # Récupérer le contexte de la caméra
                camera_context = self._get_camera_context(camera_id)
                
                # Préparer le prompt pour Gemini Vision
                prompt = self._build_vision_prompt(yolo_detections, camera_context)
                
                # Analyser l'image avec Gemini Vision
                gemini_analysis = self._analyze_with_gemini_vision(
                    image_data, 
                    prompt,
                    yolo_detections
                )
                
                gemini_time = time.time() - gemini_start
                result["gemini_vision_analysis"] = gemini_analysis
                result["processing_time"]["gemini_vision"] = f"{gemini_time:.2f}s"
                
                logger.info(f"Gemini Vision: Analyse terminée en {gemini_time:.2f}s")
                
            except Exception as e:
                logger.error(f"Erreur analyse Gemini Vision: {e}")
                result["gemini_error"] = str(e)
        
        # Étape 3: Combiner les analyses
        result["combined_analysis"] = self._combine_analyses(
            result["yolo_detections"],
            result.get("gemini_vision_analysis")
        )
        
        # Temps total
        total_time = time.time() - start_time
        result["processing_time"]["total"] = f"{total_time:.2f}s"
        
        return result
    
    def _analyze_with_gemini_vision(self, 
                                   image_data: bytes,
                                   prompt: str,
                                   yolo_detections: List[Dict]) -> Dict[str, Any]:
        """
        Analyse l'image avec Gemini Vision.
        
        Args:
            image_data: Données de l'image
            prompt: Prompt pour l'analyse
            yolo_detections: Détections YOLOv pour contexte
        
        Returns:
            Analyse contextuelle de Gemini Vision
        """
        try:
            # Convertir l'image en format PIL pour Gemini
            image = Image.open(io.BytesIO(image_data))
            
            # Générer la réponse avec Gemini Vision
            response = self.gemini_vision.generate_content([prompt, image])
            
            # Parser la réponse
            analysis_text = response.text
            
            # Extraire les informations structurées
            analysis = {
                "scene_description": self._extract_scene_description(analysis_text),
                "context_analysis": analysis_text,
                "suspicious_activity": self._detect_suspicious_activity(analysis_text),
                "risk_assessment": self._assess_risk(analysis_text, yolo_detections),
                "recommendations": self._extract_recommendations(analysis_text),
                "objects_context": self._analyze_objects_context(analysis_text, yolo_detections)
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Erreur analyse Gemini Vision: {e}")
            return {
                "error": str(e),
                "scene_description": "Erreur lors de l'analyse",
                "context_analysis": ""
            }
    
    def _build_vision_prompt(self, 
                            yolo_detections: List[Dict],
                            camera_context: Dict) -> str:
        """
        Construit le prompt pour Gemini Vision.
        
        Args:
            yolo_detections: Détections YOLOv
            camera_context: Contexte de la caméra
        
        Returns:
            Prompt formaté pour Gemini Vision
        """
        # Résumer les détections YOLOv
        detection_summary = ""
        if yolo_detections:
            detection_summary = "Détections YOLOv:\n"
            for det in yolo_detections[:10]:  # Limiter à 10
                det_type = det.get('type', 'unknown')
                confidence = det.get('confidence', 0)
                detection_summary += f"- {det_type} (confiance: {confidence:.2%})\n"
        else:
            detection_summary = "Aucune détection YOLOv."
        
        prompt = f"""
Tu es un expert en analyse vidéo de sécurité pour le système SECURIVISION.

CONTEXTE:
- Caméra: {camera_context.get('name', 'Inconnue')}
- Localisation: {camera_context.get('location', 'Non spécifiée')}
- Statut: {camera_context.get('status', 'unknown')}

DÉTECTIONS YOLOV (objets détectés):
{detection_summary}

TÂCHE:
Analyse cette image de surveillance vidéo et fournis:

1. **Description de la scène**: Décris ce que tu vois dans l'image (environnement, personnes, véhicules, objets, actions)

2. **Contexte des détections**: Pour chaque objet détecté par YOLOv, explique:
   - Le rôle/contexte de l'objet dans la scène
   - Les interactions entre les objets
   - Le comportement observé

3. **Analyse de sécurité**:
   - Y a-t-il des activités suspectes ou anormales?
   - Des comportements à risque?
   - Des situations nécessitant une attention immédiate?

4. **Évaluation des risques**:
   - Niveau de risque (0-10): 0 = normal, 10 = critique
   - Justification du niveau de risque
   - Recommandations d'action

5. **Recommandations**:
   - Actions immédiates à prendre (si nécessaire)
   - Surveillance à renforcer
   - Points d'attention

IMPORTANT:
- Sois précis et factuel
- Utilise les détections YOLOv comme point de départ
- Analyse le contexte global de la scène
- Identifie les patterns et comportements
- Réponds en français

Analyse cette image maintenant:
"""
        return prompt
    
    def _extract_scene_description(self, analysis_text: str) -> str:
        """Extrait la description de la scène depuis l'analyse."""
        # Chercher la section "Description de la scène"
        lines = analysis_text.split('\n')
        description = []
        in_section = False
        
        for line in lines:
            if 'description' in line.lower() and 'scène' in line.lower():
                in_section = True
                continue
            if in_section:
                if line.strip() and not line.startswith('**') and not line.startswith('#'):
                    description.append(line.strip())
                elif line.startswith('**') or line.startswith('#'):
                    break
        
        return ' '.join(description) if description else analysis_text[:200]
    
    def _detect_suspicious_activity(self, analysis_text: str) -> bool:
        """Détecte si l'analyse mentionne des activités suspectes."""
        suspicious_keywords = [
            'suspect', 'anormal', 'risque', 'danger', 'alerte',
            'intrusion', 'menace', 'problème', 'critique', 'urgent'
        ]
        
        text_lower = analysis_text.lower()
        return any(keyword in text_lower for keyword in suspicious_keywords)
    
    def _assess_risk(self, analysis_text: str, yolo_detections: List[Dict]) -> Dict[str, Any]:
        """Évalue le niveau de risque."""
        # Chercher un score de risque dans le texte
        import re
        risk_match = re.search(r'risque[:\s]+(\d+)', analysis_text, re.IGNORECASE)
        risk_level = int(risk_match.group(1)) if risk_match else 0
        
        # Ajuster selon les détections YOLOv
        if yolo_detections:
            critical_types = ['person', 'car', 'truck', 'bus']
            has_critical = any(det.get('type') in critical_types for det in yolo_detections)
            if has_critical and risk_level < 5:
                risk_level = 5
        
        return {
            "level": min(risk_level, 10),
            "justification": self._extract_risk_justification(analysis_text),
            "requires_alert": risk_level >= 7
        }
    
    def _extract_risk_justification(self, analysis_text: str) -> str:
        """Extrait la justification du niveau de risque."""
        # Chercher la section justification
        lines = analysis_text.split('\n')
        justification = []
        in_section = False
        
        for line in lines:
            if 'justification' in line.lower() or 'risque' in line.lower():
                in_section = True
                continue
            if in_section and line.strip():
                if line.startswith('**') or line.startswith('#'):
                    break
                justification.append(line.strip())
        
        return ' '.join(justification[:3]) if justification else "Analyse basée sur la scène observée"
    
    def _extract_recommendations(self, analysis_text: str) -> List[str]:
        """Extrait les recommandations depuis l'analyse."""
        recommendations = []
        lines = analysis_text.split('\n')
        in_section = False
        
        for line in lines:
            if 'recommandation' in line.lower():
                in_section = True
                continue
            if in_section:
                if line.strip() and (line.startswith('-') or line.startswith('•')):
                    rec = line.strip().lstrip('-•').strip()
                    if rec:
                        recommendations.append(rec)
                elif line.startswith('**') or line.startswith('#'):
                    break
        
        return recommendations[:5]  # Limiter à 5 recommandations
    
    def _analyze_objects_context(self, 
                                analysis_text: str,
                                yolo_detections: List[Dict]) -> Dict[str, str]:
        """Analyse le contexte de chaque objet détecté."""
        context = {}
        
        for det in yolo_detections:
            det_type = det.get('type', 'unknown')
            # Chercher des mentions de ce type dans l'analyse
            if det_type.lower() in analysis_text.lower():
                # Extraire le contexte autour de cette mention
                context[det_type] = f"Contexte analysé pour {det_type}"
        
        return context
    
    def _get_camera_context(self, camera_id: int) -> Dict[str, Any]:
        """Récupère le contexte de la caméra."""
        try:
            camera = Camera.objects.get(id=camera_id)
            return {
                "name": camera.name,
                "location": camera.location,
                "status": camera.status,
                "camera_id": camera_id
            }
        except Exception as e:
            logger.warning(f"Erreur récupération contexte caméra {camera_id}: {e}")
            return {
                "name": f"Caméra {camera_id}",
                "location": "Inconnue",
                "status": "unknown",
                "camera_id": camera_id
            }
    
    def _combine_analyses(self,
                         yolo_detections: List[Dict],
                         gemini_analysis: Optional[Dict]) -> Dict[str, Any]:
        """
        Combine les analyses YOLOv et Gemini Vision.
        
        Args:
            yolo_detections: Détections YOLOv
            gemini_analysis: Analyse Gemini Vision
        
        Returns:
            Analyse combinée
        """
        combined = {
            "total_detections": len(yolo_detections),
            "detection_types": list(set(det.get('type') for det in yolo_detections)),
            "has_gemini_analysis": gemini_analysis is not None
        }
        
        if gemini_analysis:
            combined.update({
                "scene_understood": True,
                "scene_description": gemini_analysis.get("scene_description", ""),
                "suspicious_activity": gemini_analysis.get("suspicious_activity", False),
                "risk_assessment": gemini_analysis.get("risk_assessment", {}),
                "recommendations": gemini_analysis.get("recommendations", []),
                "context_analysis": gemini_analysis.get("context_analysis", "")
            })
            
            # Créer une alerte si nécessaire
            risk_level = gemini_analysis.get("risk_assessment", {}).get("level", 0)
            if risk_level >= 7:
                combined["requires_immediate_attention"] = True
                combined["alert_message"] = f"Risque élevé détecté (niveau {risk_level}/10)"
        else:
            combined["scene_understood"] = False
            combined["scene_description"] = "Analyse contextuelle non disponible"
        
        return combined


# Instance globale
video_vision_analyzer = VideoVisionAnalyzer()

