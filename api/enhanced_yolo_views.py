"""
Vues pour le YOLO amélioré avec détection multiple
"""
import logging
import base64
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from .enhanced_yolo import enhanced_yolo

logger = logging.getLogger(__name__)


@api_view(['POST'])
@permission_classes([AllowAny])  # Temporairement AllowAny pour test
def enhanced_yolo_analyze(request):
    """
    Analyse une image avec YOLO amélioré (détection multiple avec couleurs)
    
    POST /api/enhanced-yolo/analyze/
    {
        "image_data": "base64_encoded_image",
        "camera_id": 1,
        "min_confidence": 0.4,
        "filter_non_security": true
    }
    """
    try:
        if not enhanced_yolo.model:
            return Response(
                {"error": "YOLO amélioré non disponible"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        image_data = None
        camera_id = request.data.get('camera_id')
        min_confidence = float(request.data.get('min_confidence', 0.4))
        filter_non_security = request.data.get('filter_non_security', True)
        
        # Récupérer l'image
        if 'image' in request.FILES:
            image_data = request.FILES['image'].read()
        elif 'image_data' in request.data:
            image_data_str = request.data['image_data']
            if image_data_str.startswith('data:image'):
                image_data_str = image_data_str.split(',')[1]
            image_data = base64.b64decode(image_data_str)
        else:
            return Response(
                {"error": "image_data ou image requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not camera_id:
            return Response(
                {"error": "camera_id requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Analyser avec YOLO amélioré
        result = enhanced_yolo.analyze_frame(
            image_data=image_data,
            camera_id=camera_id,
            min_confidence=min_confidence
        )
        
        # Ajouter le résumé des détections
        if 'detections' in result:
            result['summary'] = enhanced_yolo.get_detection_summary(result['detections'])
        
        return Response(result, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur analyse YOLO amélioré: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )





















