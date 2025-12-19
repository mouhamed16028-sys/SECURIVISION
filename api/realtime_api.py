"""
API temps réel synchronisée pour statistiques et alertes
"""
import logging
from typing import Dict, List, Optional, Any
from django.utils import timezone
from django.db.models import Count, Q, Avg, Max, Min
from django.db.models.functions import TruncHour, TruncDay
from datetime import timedelta
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from .models import Camera, Incident, Alert, AIDetection, HybridAnalysis

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_realtime_stats(request):
    """
    Statistiques en temps réel du système
    
    Returns:
        Statistiques live synchronisées
    """
    try:
        # Période par défaut: dernière heure
        hours = int(request.query_params.get('hours', 1))
        since = timezone.now() - timedelta(hours=hours)
        
        # Statistiques caméras
        total_cameras = Camera.objects.count()
        cameras_online = Camera.objects.filter(status='active').count()
        cameras_offline = total_cameras - cameras_online
        
        # Statistiques incidents
        active_incidents = Incident.objects.filter(is_resolved=False).count()
        recent_incidents = Incident.objects.filter(timestamp__gte=since).count()
        resolved_today = Incident.objects.filter(
            is_resolved=True,
            timestamp__gte=timezone.now().replace(hour=0, minute=0, second=0)
        ).count()
        
        # Statistiques alertes
        active_alerts = Alert.objects.filter(incident__is_resolved=False).count()
        critical_alerts = Alert.objects.filter(
            incident__is_resolved=False,
            alert_level='critical'
        ).count()
        high_alerts = Alert.objects.filter(
            incident__is_resolved=False,
            alert_level='high'
        ).count()
        
        # Statistiques détections
        recent_detections = AIDetection.objects.filter(timestamp__gte=since).count()
        detections_by_type = AIDetection.objects.filter(
            timestamp__gte=since
        ).values('detection_type').annotate(
            count=Count('id'),
            avg_confidence=Avg('confidence')
        ).order_by('-count')[:10]
        
        # Statistiques analyses hybrides
        recent_analyses = HybridAnalysis.objects.filter(timestamp__gte=since).count()
        real_incidents_count = HybridAnalysis.objects.filter(
            timestamp__gte=since,
            is_real_incident=True
        ).count()
        
        # Tendances (dernières 24h par heure)
        last_24h = timezone.now() - timedelta(hours=24)
        hourly_incidents = Incident.objects.filter(
            timestamp__gte=last_24h
        ).annotate(
            hour=TruncHour('timestamp')
        ).values('hour').annotate(
            count=Count('id')
        ).order_by('hour')
        
        hourly_detections = AIDetection.objects.filter(
            timestamp__gte=last_24h
        ).annotate(
            hour=TruncHour('timestamp')
        ).values('hour').annotate(
            count=Count('id')
        ).order_by('hour')
        
        return Response({
            "timestamp": timezone.now().isoformat(),
            "period_hours": hours,
            "cameras": {
                "total": total_cameras,
                "online": cameras_online,
                "offline": cameras_offline,
                "online_percentage": (cameras_online / total_cameras * 100) if total_cameras > 0 else 0
            },
            "incidents": {
                "active": active_incidents,
                "recent": recent_incidents,
                "resolved_today": resolved_today,
                "trend_hourly": [
                    {
                        "hour": item['hour'].isoformat(),
                        "count": item['count']
                    }
                    for item in hourly_incidents
                ]
            },
            "alerts": {
                "active": active_alerts,
                "critical": critical_alerts,
                "high": high_alerts,
                "by_level": {
                    "critical": critical_alerts,
                    "high": high_alerts,
                    "medium": Alert.objects.filter(
                        incident__is_resolved=False,
                        alert_level='medium'
                    ).count(),
                    "low": Alert.objects.filter(
                        incident__is_resolved=False,
                        alert_level='low'
                    ).count()
                }
            },
            "detections": {
                "recent_count": recent_detections,
                "by_type": [
                    {
                        "type": item['detection_type'],
                        "count": item['count'],
                        "avg_confidence": item['avg_confidence']
                    }
                    for item in detections_by_type
                ],
                "trend_hourly": [
                    {
                        "hour": item['hour'].isoformat(),
                        "count": item['count']
                    }
                    for item in hourly_detections
                ]
            },
            "hybrid_analysis": {
                "recent_count": recent_analyses,
                "real_incidents": real_incidents_count,
                "false_positives": recent_analyses - real_incidents_count,
                "accuracy": (real_incidents_count / recent_analyses * 100) if recent_analyses > 0 else 0
            },
            "system_health": {
                "status": "healthy" if active_incidents == 0 and cameras_offline == 0 else "warning",
                "uptime_percentage": (cameras_online / total_cameras * 100) if total_cameras > 0 else 0
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur stats temps réel: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_realtime_alerts(request):
    """
    Alertes actives en temps réel
    
    Query params:
    - limit: Nombre max d'alertes (défaut: 20)
    - level: Filtrer par niveau (critical, high, medium, low)
    """
    try:
        limit = int(request.query_params.get('limit', 20))
        level_filter = request.query_params.get('level')
        
        query = Alert.objects.filter(
            incident__is_resolved=False
        ).select_related('incident', 'incident__camera').order_by('-created_at')
        
        if level_filter:
            query = query.filter(alert_level=level_filter)
        
        alerts = query[:limit]
        
        results = []
        for alert in alerts:
            results.append({
                "id": alert.id,
                "level": alert.alert_level,
                "message": alert.message,
                "is_acknowledged": alert.is_acknowledged,
                "incident": {
                    "id": alert.incident.id,
                    "type": alert.incident.incident_type,
                    "camera": {
                        "id": alert.incident.camera.id,
                        "name": alert.incident.camera.name,
                        "location": alert.incident.camera.location
                    },
                    "timestamp": alert.incident.timestamp.isoformat()
                },
                "created_at": alert.created_at.isoformat()
            })
        
        return Response({
            "count": len(results),
            "alerts": results,
            "timestamp": timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur alertes temps réel: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_realtime_detections(request):
    """
    Détections récentes en temps réel
    
    Query params:
    - limit: Nombre max (défaut: 50)
    - camera_id: Filtrer par caméra
    - type: Filtrer par type de détection
    - minutes: Période en minutes (défaut: 60)
    """
    try:
        limit = int(request.query_params.get('limit', 50))
        camera_id = request.query_params.get('camera_id')
        detection_type = request.query_params.get('type')
        minutes = int(request.query_params.get('minutes', 60))
        
        since = timezone.now() - timedelta(minutes=minutes)
        
        query = AIDetection.objects.filter(
            timestamp__gte=since
        ).select_related('camera').order_by('-timestamp')
        
        if camera_id:
            query = query.filter(camera_id=camera_id)
        
        if detection_type:
            query = query.filter(detection_type=detection_type)
        
        detections = query[:limit]
        
        results = []
        for det in detections:
            results.append({
                "id": det.id,
                "type": det.detection_type,
                "confidence": det.confidence,
                "bbox": {
                    "x": det.bbox_x,
                    "y": det.bbox_y,
                    "width": det.bbox_width,
                    "height": det.bbox_height
                },
                "camera": {
                    "id": det.camera.id,
                    "name": det.camera.name,
                    "location": det.camera.location
                },
                "timestamp": det.timestamp.isoformat()
            })
        
        return Response({
            "count": len(results),
            "period_minutes": minutes,
            "detections": results,
            "timestamp": timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur détections temps réel: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_camera_realtime_status(request, camera_id):
    """
    Statut temps réel d'une caméra spécifique
    """
    try:
        camera = Camera.objects.get(id=camera_id)
        
        # Dernière heure
        last_hour = timezone.now() - timedelta(hours=1)
        
        # Détections récentes
        recent_detections = AIDetection.objects.filter(
            camera=camera,
            timestamp__gte=last_hour
        ).count()
        
        # Incidents récents
        recent_incidents = Incident.objects.filter(
            camera=camera,
            timestamp__gte=last_hour
        ).count()
        
        # Dernière détection
        last_detection = AIDetection.objects.filter(
            camera=camera
        ).order_by('-timestamp').first()
        
        # Dernier incident
        last_incident = Incident.objects.filter(
            camera=camera
        ).order_by('-timestamp').first()
        
        return Response({
            "camera": {
                "id": camera.id,
                "name": camera.name,
                "location": camera.location,
                "status": camera.status,
                "ip_address": camera.ip_address
            },
            "last_hour": {
                "detections": recent_detections,
                "incidents": recent_incidents
            },
            "last_detection": {
                "id": last_detection.id,
                "type": last_detection.detection_type,
                "confidence": last_detection.confidence,
                "timestamp": last_detection.timestamp.isoformat()
            } if last_detection else None,
            "last_incident": {
                "id": last_incident.id,
                "type": last_incident.incident_type,
                "is_resolved": last_incident.is_resolved,
                "timestamp": last_incident.timestamp.isoformat()
            } if last_incident else None,
            "timestamp": timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Camera.DoesNotExist:
        return Response(
            {"error": "Caméra non trouvée"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Erreur statut caméra temps réel: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_historical_data(request):
    """
    Données historiques pour graphiques
    
    Query params:
    - days: Nombre de jours (défaut: 7)
    - metric: Métrique (incidents, detections, alerts)
    """
    try:
        days = int(request.query_params.get('days', 7))
        metric = request.query_params.get('metric', 'incidents')
        
        since = timezone.now() - timedelta(days=days)
        
        if metric == 'incidents':
            data = Incident.objects.filter(
                timestamp__gte=since
            ).annotate(
                day=TruncDay('timestamp')
            ).values('day').annotate(
                count=Count('id')
            ).order_by('day')
        elif metric == 'detections':
            data = AIDetection.objects.filter(
                timestamp__gte=since
            ).annotate(
                day=TruncDay('timestamp')
            ).values('day').annotate(
                count=Count('id')
            ).order_by('day')
        elif metric == 'alerts':
            data = Alert.objects.filter(
                created_at__gte=since
            ).annotate(
                day=TruncDay('created_at')
            ).values('day').annotate(
                count=Count('id')
            ).order_by('day')
        else:
            return Response(
                {"error": "Métrique invalide. Utilisez: incidents, detections, alerts"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        return Response({
            "metric": metric,
            "period_days": days,
            "data": [
                {
                    "date": item['day'].isoformat(),
                    "count": item['count']
                }
                for item in data
            ],
            "timestamp": timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur données historiques: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )





















