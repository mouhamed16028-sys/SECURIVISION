"""
Système d'analytics synchronisé avec l'API temps réel et l'intelligence contextuelle
"""
import logging
from typing import Dict, List, Optional, Any
from django.utils import timezone
from django.db.models import Count, Q, Avg, Max, Min, Sum
from django.db.models.functions import TruncHour, TruncDay, TruncWeek
from datetime import timedelta
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status

from .models import Camera, Incident, Alert, AIDetection, HybridAnalysis

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([AllowAny])  # Permettre l'accès pour les dashboards
def analytics_comprehensive(request):
    """
    Analytics complet synchronisé avec toutes les données
    
    Query params:
    - period: 'hour', 'day', 'week', 'month' (défaut: 'day')
    - days: nombre de jours (défaut: 30)
    """
    try:
        period = request.query_params.get('period', 'day')
        days = int(request.query_params.get('days', 30))
        
        since = timezone.now() - timedelta(days=days)
        
        # ===== STATISTIQUES INCIDENTS =====
        incidents = Incident.objects.filter(timestamp__gte=since)
        total_incidents = incidents.count()
        active_incidents = incidents.filter(is_resolved=False).count()
        resolved_incidents = incidents.filter(is_resolved=True).count()
        
        # Incidents par type
        incidents_by_type = incidents.values('incident_type').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Incidents par caméra
        incidents_by_camera = incidents.values('camera__name').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # ===== STATISTIQUES INTELLIGENCE CONTEXTUELLE =====
        hybrid_analyses = HybridAnalysis.objects.filter(timestamp__gte=since)
        total_analyses = hybrid_analyses.count()
        real_incidents = hybrid_analyses.filter(is_real_incident=True).count()
        false_positives = total_analyses - real_incidents
        
        # Taux de précision
        accuracy_rate = (real_incidents / total_analyses * 100) if total_analyses > 0 else 0
        false_positive_rate = (false_positives / total_analyses * 100) if total_analyses > 0 else 0
        
        # Incidents par sévérité (depuis HybridAnalysis)
        try:
            incidents_by_severity = hybrid_analyses.filter(
                is_real_incident=True
            ).extra(
                select={'severity': "CASE WHEN risk_level >= 8 THEN 'HIGH' WHEN risk_level >= 5 THEN 'MEDIUM' ELSE 'LOW' END"}
            ).values('severity').annotate(
                count=Count('id')
            )
        except Exception as e:
            logger.warning(f"Erreur calcul sévérité: {e}")
            incidents_by_severity = []
        
        # ===== STATISTIQUES DÉTECTIONS =====
        detections = AIDetection.objects.filter(timestamp__gte=since)
        total_detections = detections.count()
        
        # Détections par type
        detections_by_type = detections.values('detection_type').annotate(
            count=Count('id'),
            avg_confidence=Avg('confidence')
        ).order_by('-count')[:15]
        
        # ===== STATISTIQUES ALERTES =====
        alerts = Alert.objects.filter(created_at__gte=since)
        total_alerts = alerts.count()
        active_alerts = Alert.objects.filter(
            incident__is_resolved=False
        ).count()
        
        # Alertes par niveau
        alerts_by_level = alerts.values('alert_level').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # ===== STATISTIQUES CAMÉRAS =====
        total_cameras = Camera.objects.count()
        cameras_online = Camera.objects.filter(status='active').count()
        cameras_offline = total_cameras - cameras_online
        
        # ===== TENDANCES TEMPORELLES =====
        if period == 'hour':
            trunc_func = TruncHour('timestamp')
        elif period == 'week':
            trunc_func = TruncWeek('timestamp')
        else:
            trunc_func = TruncDay('timestamp')
        
        # Tendances incidents
        incident_trends = incidents.annotate(
            period=trunc_func
        ).values('period').annotate(
            count=Count('id'),
            resolved=Count('id', filter=Q(is_resolved=True)),
            active=Count('id', filter=Q(is_resolved=False))
        ).order_by('period')
        
        # Tendances détections
        detection_trends = detections.annotate(
            period=trunc_func
        ).values('period').annotate(
            count=Count('id')
        ).order_by('period')
        
        # Tendances intelligence (vrais vs faux positifs)
        intelligence_trends = hybrid_analyses.annotate(
            period=trunc_func
        ).values('period').annotate(
            total=Count('id'),
            real=Count('id', filter=Q(is_real_incident=True)),
            false_positive=Count('id', filter=Q(is_real_incident=False))
        ).order_by('period')
        
        # ===== MÉTRIQUES DE PERFORMANCE =====
        # Taux de résolution
        resolution_rate = (resolved_incidents / total_incidents * 100) if total_incidents > 0 else 0
        
        # Temps moyen de résolution (si disponible)
        resolved_with_timestamps = incidents.filter(
            is_resolved=True,
            timestamp__isnull=False
        )
        
        # Détections par heure (moyenne)
        detections_per_hour = total_detections / (days * 24) if days > 0 else 0
        
        # Incidents par jour (moyenne)
        incidents_per_day = total_incidents / days if days > 0 else 0
        
        return Response({
            "timestamp": timezone.now().isoformat(),
            "period": period,
            "days": days,
            "summary": {
                "incidents": {
                    "total": total_incidents,
                    "active": active_incidents,
                    "resolved": resolved_incidents,
                    "resolution_rate": round(resolution_rate, 1),
                    "per_day_avg": round(incidents_per_day, 2)
                },
                "intelligence": {
                    "total_analyses": total_analyses,
                    "real_incidents": real_incidents,
                    "false_positives": false_positives,
                    "accuracy_rate": round(accuracy_rate, 1),
                    "false_positive_rate": round(false_positive_rate, 1)
                },
                "detections": {
                    "total": total_detections,
                    "per_hour_avg": round(detections_per_hour, 2)
                },
                "alerts": {
                    "total": total_alerts,
                    "active": active_alerts
                },
                "cameras": {
                    "total": total_cameras,
                    "online": cameras_online,
                    "offline": cameras_offline,
                    "online_percentage": round((cameras_online / total_cameras * 100) if total_cameras > 0 else 0, 1)
                }
            },
            "breakdown": {
                "incidents_by_type": [
                    {
                        "type": item['incident_type'],
                        "count": item['count']
                    }
                    for item in incidents_by_type
                ],
                "incidents_by_camera": [
                    {
                        "camera": item['camera__name'],
                        "count": item['count']
                    }
                    for item in incidents_by_camera
                ],
                "incidents_by_severity": [
                    {
                        "severity": item['severity'],
                        "count": item['count']
                    }
                    for item in incidents_by_severity
                ],
                "detections_by_type": [
                    {
                        "type": item['detection_type'],
                        "count": item['count'],
                        "avg_confidence": round(item['avg_confidence'], 3) if item['avg_confidence'] else 0
                    }
                    for item in detections_by_type
                ],
                "alerts_by_level": [
                    {
                        "level": item['alert_level'],
                        "count": item['count']
                    }
                    for item in alerts_by_level
                ]
            },
            "trends": {
                "incidents": [
                    {
                        "period": item['period'].isoformat() if item['period'] else None,
                        "count": item['count'],
                        "resolved": item['resolved'],
                        "active": item['active']
                    }
                    for item in incident_trends
                ],
                "detections": [
                    {
                        "period": item['period'].isoformat() if item['period'] else None,
                        "count": item['count']
                    }
                    for item in detection_trends
                ],
                "intelligence": [
                    {
                        "period": item['period'].isoformat() if item['period'] else None,
                        "total": item['total'],
                        "real": item['real'],
                        "false_positive": item['false_positive']
                    }
                    for item in intelligence_trends
                ]
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur analytics complet: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def analytics_intelligence_performance(request):
    """
    Analytics spécifiques à l'intelligence contextuelle
    
    Query params:
    - days: nombre de jours (défaut: 7)
    """
    try:
        days = int(request.query_params.get('days', 7))
        since = timezone.now() - timedelta(days=days)
        
        analyses = HybridAnalysis.objects.filter(timestamp__gte=since)
        
        # Performance globale
        total = analyses.count()
        real_incidents = analyses.filter(is_real_incident=True).count()
        false_positives = total - real_incidents
        
        # Performance par caméra
        performance_by_camera = analyses.values('camera__name').annotate(
            total=Count('id'),
            real=Count('id', filter=Q(is_real_incident=True)),
            false_positive=Count('id', filter=Q(is_real_incident=False))
        ).annotate(
            accuracy=Avg('is_real_incident')
        ).order_by('-total')[:10]
        
        # Performance par niveau de risque
        performance_by_risk = analyses.values('risk_level').annotate(
            total=Count('id'),
            real=Count('id', filter=Q(is_real_incident=True))
        ).order_by('-risk_level')
        
        # Évolution de la précision (par jour)
        daily_performance = analyses.annotate(
            day=TruncDay('timestamp')
        ).values('day').annotate(
            total=Count('id'),
            real=Count('id', filter=Q(is_real_incident=True)),
            false_positive=Count('id', filter=Q(is_real_incident=False))
        ).annotate(
            accuracy=Avg('is_real_incident') * 100
        ).order_by('day')
        
        return Response({
            "period_days": days,
            "summary": {
                "total_analyses": total,
                "real_incidents": real_incidents,
                "false_positives": false_positives,
                "accuracy_rate": round((real_incidents / total * 100) if total > 0 else 0, 1),
                "false_positive_rate": round((false_positives / total * 100) if total > 0 else 0, 1)
            },
            "by_camera": [
                {
                    "camera": item['camera__name'],
                    "total": item['total'],
                    "real": item['real'],
                    "false_positive": item['false_positive'],
                    "accuracy_rate": round(item['accuracy'] * 100, 1) if item['accuracy'] else 0
                }
                for item in performance_by_camera
            ],
            "by_risk_level": [
                {
                    "risk_level": item['risk_level'],
                    "total": item['total'],
                    "real": item['real'],
                    "accuracy_rate": round((item['real'] / item['total'] * 100) if item['total'] > 0 else 0, 1)
                }
                for item in performance_by_risk
            ],
            "daily_evolution": [
                {
                    "date": item['day'].isoformat() if item['day'] else None,
                    "total": item['total'],
                    "real": item['real'],
                    "false_positive": item['false_positive'],
                    "accuracy_rate": round(item['accuracy'], 1) if item['accuracy'] else 0
                }
                for item in daily_performance
            ],
            "timestamp": timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur analytics intelligence: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def analytics_comparison(request):
    """
    Comparaison avant/après intelligence contextuelle
    
    Montre l'amélioration apportée par l'intelligence contextuelle
    """
    try:
        days = int(request.query_params.get('days', 30))
        since = timezone.now() - timedelta(days=days)
        
        # Total détections YOLO
        total_detections = AIDetection.objects.filter(timestamp__gte=since).count()
        
        # Analyses avec intelligence
        analyses = HybridAnalysis.objects.filter(timestamp__gte=since)
        total_analyses = analyses.count()
        real_incidents = analyses.filter(is_real_incident=True).count()
        false_positives = analyses.filter(is_real_incident=False).count()
        
        # Incidents créés (avec intelligence)
        incidents_created = Incident.objects.filter(timestamp__gte=since).count()
        
        # Estimation : sans intelligence, toutes les détections "person" créeraient un incident
        person_detections = AIDetection.objects.filter(
            timestamp__gte=since,
            detection_type='person'
        ).count()
        
        # Calcul de l'amélioration
        if total_analyses > 0:
            false_positive_rate_with_intelligence = (false_positives / total_analyses * 100)
        else:
            false_positive_rate_with_intelligence = 0
        
        # Estimation du taux sans intelligence (hypothèse: 80-90%)
        estimated_false_positive_rate_without = 85  # Estimation
        
        improvement = estimated_false_positive_rate_without - false_positive_rate_with_intelligence
        
        return Response({
            "period_days": days,
            "comparison": {
                "without_intelligence": {
                    "estimated_incidents": person_detections,  # Toutes les personnes = incidents
                    "estimated_false_positive_rate": estimated_false_positive_rate_without,
                    "description": "Estimation: Sans intelligence, toutes les détections 'person' créeraient un incident"
                },
                "with_intelligence": {
                    "total_analyses": total_analyses,
                    "real_incidents": real_incidents,
                    "false_positives": false_positives,
                    "actual_incidents_created": incidents_created,
                    "false_positive_rate": round(false_positive_rate_with_intelligence, 1),
                    "accuracy_rate": round((real_incidents / total_analyses * 100) if total_analyses > 0 else 0, 1)
                },
                "improvement": {
                    "false_positive_reduction": round(improvement, 1),
                    "incidents_avoided": person_detections - incidents_created,
                    "improvement_percentage": round((improvement / estimated_false_positive_rate_without * 100) if estimated_false_positive_rate_without > 0 else 0, 1)
                }
            },
            "timestamp": timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur analytics comparaison: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([AllowAny])
def analytics_dashboard_data(request):
    """
    Données complètes pour dashboard synchronisé
    
    Combine toutes les métriques en un seul endpoint
    """
    try:
        # Créer un objet mock pour les requêtes
        class MockRequest:
            def __init__(self, query_params):
                self.query_params = query_params
        
        mock_request = MockRequest(request.query_params)
        
        # Stats temps réel
        try:
            from .realtime_api import get_realtime_stats
            realtime_response = get_realtime_stats(mock_request)
            realtime_data = realtime_response.data if hasattr(realtime_response, 'data') else {}
        except Exception as e:
            logger.warning(f"Erreur récupération stats temps réel: {e}")
            realtime_data = {}
        
        # Analytics complets (appel récursif)
        comprehensive_response = analytics_comprehensive(mock_request)
        comprehensive_data = comprehensive_response.data if hasattr(comprehensive_response, 'data') else {}
        
        # Performance intelligence (appel récursif)
        intelligence_response = analytics_intelligence_performance(mock_request)
        intelligence_data = intelligence_response.data if hasattr(intelligence_response, 'data') else {}
        
        return Response({
            "realtime": realtime_data,
            "comprehensive": comprehensive_data,
            "intelligence": intelligence_data,
            "timestamp": timezone.now().isoformat(),
            "synchronized": True
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Erreur dashboard data: {e}")
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

