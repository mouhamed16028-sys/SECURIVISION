from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CameraViewSet, IncidentViewSet, AlertViewSet, AIDetectionViewSet,
    receive_ia_detection, sync_milestone_cameras,
    analytics_incidents_daily, analytics_incidents_by_type,
    analytics_cameras_status, analytics_performance_metrics,
    yolo_analyze_frame, yolo_detection_stats, yolo_recent_detections,
    chat_with_bot, add_webcam_quick,
    dashboard_stats, incident_timeline, detection_analytics,
    get_incident_captures, get_capture_image, get_capture_thumbnail,
    trigger_incident_capture, cleanup_incidents, resolve_incident, delete_incident,
    reset_camera,
    get_system_config, update_system_config, get_cameras_config, update_camera_status, add_camera
)


# Imports des endpoints temps réel
try:
    from .realtime_api import (
        get_realtime_stats, get_realtime_alerts, get_realtime_detections,
        get_camera_realtime_status, get_historical_data
    )
    REALTIME_ENDPOINTS_AVAILABLE = True
except ImportError:
    REALTIME_ENDPOINTS_AVAILABLE = False
    # Créer des fonctions de remplacement
    def _realtime_not_available(*args, **kwargs):
        from rest_framework.response import Response
        from rest_framework import status
        return Response(
            {"error": "Endpoints temps réel non disponibles"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    get_realtime_stats = _realtime_not_available
    get_realtime_alerts = _realtime_not_available
    get_realtime_detections = _realtime_not_available
    get_camera_realtime_status = _realtime_not_available
    get_historical_data = _realtime_not_available
from dashboard.views import ai_chat_endpoint

# Fichiers Gemini/Hybrid supprimés - fonctionnalités non utilisées

# Import optionnel pour YOLO amélioré
try:
    from .enhanced_yolo_views import enhanced_yolo_analyze
    ENHANCED_YOLO_AVAILABLE = True
except ImportError:
    ENHANCED_YOLO_AVAILABLE = False
    def _enhanced_yolo_not_available(*args, **kwargs):
        from rest_framework.response import Response
        from rest_framework import status
        return Response(
            {"error": "YOLO amélioré non disponible"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    enhanced_yolo_analyze = _enhanced_yolo_not_available

# Imports des endpoints analytics synchronisés
try:
    from .synchronized_analytics import (
        analytics_comprehensive,
        analytics_intelligence_performance,
        analytics_comparison,
        analytics_dashboard_data
    )
    SYNCHRONIZED_ANALYTICS_AVAILABLE = True
except ImportError:
    SYNCHRONIZED_ANALYTICS_AVAILABLE = False
    def _analytics_not_available(*args, **kwargs):
        from rest_framework.response import Response
        from rest_framework import status
        return Response(
            {"error": "Analytics synchronisés non disponibles"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE
        )
    analytics_comprehensive = _analytics_not_available
    analytics_intelligence_performance = _analytics_not_available
    analytics_comparison = _analytics_not_available
    analytics_dashboard_data = _analytics_not_available

router = DefaultRouter()
router.register(r'cameras', CameraViewSet)
router.register(r'incidents', IncidentViewSet)
router.register(r'alerts', AlertViewSet)
router.register(r'ai-detections', AIDetectionViewSet, basename='ai-detections')

urlpatterns = [
    # ===== ENDPOINTS LEGACY (conserv�s pour compatibilit�) =====
    path('ia/detections/', receive_ia_detection, name='ia-detections'),  # Legacy - utiliser yolo/analyze/ maintenant
    path('ai/chat/', ai_chat_endpoint, name='ai-chat'),  # Legacy - utiliser chatbot/chat/ maintenant
    
    # ===== ENDPOINTS MILESTONE =====
    path('milestone/cameras/sync/', sync_milestone_cameras, name='milestone-sync'),
    
    # ===== ENDPOINTS DASHBOARD STATISTIQUES =====
    path('dashboard/stats/', dashboard_stats, name='dashboard-stats'),
    path('dashboard/timeline/', incident_timeline, name='dashboard-timeline'),
    path('dashboard/detections/', detection_analytics, name='dashboard-detections'),
    
    # ===== ENDPOINTS ANALYTICS (SYNCHRONISÉS) =====
    path('analytics/incidents-daily/', analytics_incidents_daily, name='analytics-incidents-daily'),
    path('analytics/incidents-by-type/', analytics_incidents_by_type, name='analytics-incidents-by-type'),
    path('analytics/cameras-status/', analytics_cameras_status, name='analytics-cameras-status'),
    path('analytics/performance-metrics/', analytics_performance_metrics, name='analytics-performance-metrics'),
    
    # ===== ENDPOINTS ANALYTICS SYNCHRONISÉS (NOUVEAUX) =====
    path('analytics/comprehensive/', analytics_comprehensive, name='analytics-comprehensive'),
    path('analytics/intelligence-performance/', analytics_intelligence_performance, name='analytics-intelligence-performance'),
    path('analytics/comparison/', analytics_comparison, name='analytics-comparison'),
    path('analytics/dashboard-data/', analytics_dashboard_data, name='analytics-dashboard-data'),
    
    # ===== ENDPOINTS YOLO (NOUVEAUX) =====
    path('yolo/analyze/', yolo_analyze_frame, name='yolo-analyze'),
    path('yolo/stats/', yolo_detection_stats, name='yolo-stats'),
    path('yolo/detections/', yolo_recent_detections, name='yolo-detections'),
    
    # ===== ENDPOINT YOLO AMÉLIORÉ (NOUVEAU) =====
    path('enhanced-yolo/analyze/', enhanced_yolo_analyze, name='enhanced-yolo-analyze'),
    
    # ===== ENDPOINT CHATBOT INTELLIGENT (NOUVEAU) =====
    path('chatbot/chat/', chat_with_bot, name='chatbot-chat'),
    
    # ===== ENDPOINT AJOUT WEBCAM RAPIDE =====
    path('cameras/add-webcam/', add_webcam_quick, name='add-webcam-quick'),
    
    # ===== ENDPOINTS TEMPS RÉEL (NOUVEAUX) =====
    path('realtime/stats/', get_realtime_stats, name='realtime-stats'),
    path('realtime/alerts/', get_realtime_alerts, name='realtime-alerts'),
    path('realtime/detections/', get_realtime_detections, name='realtime-detections'),
    path('realtime/camera/<int:camera_id>/', get_camera_realtime_status, name='realtime-camera'),
    path('realtime/historical/', get_historical_data, name='realtime-historical'),
    
    # ===== ENDPOINTS NETTOYAGE =====
    path('incidents/cleanup/', cleanup_incidents, name='cleanup-incidents'),
    
    # ===== ENDPOINTS ACTIONS SUR INCIDENTS =====
    path('incidents/<int:incident_id>/resolve/', resolve_incident, name='resolve-incident'),
    path('incidents/<int:incident_id>/delete/', delete_incident, name='delete-incident'),
    
    # ===== ENDPOINTS CAMÉRA =====
    path('camera/reset/', reset_camera, name='camera-reset'),
    
    # ===== ENDPOINTS CONFIGURATION SYSTÈME =====
    path('config/system/', get_system_config, name='get-system-config'),
    path('config/system/update/', update_system_config, name='update-system-config'),
    path('config/cameras/', get_cameras_config, name='get-cameras-config'),
    path('config/camera/status/', update_camera_status, name='update-camera-status'),
    path('config/camera/add/', add_camera, name='add-camera'),
    
    # ===== ENDPOINTS CAPTURES D'INCIDENTS =====
    path('incidents/<int:incident_id>/captures/', get_incident_captures, name='incident-captures'),
    path('incidents/<int:incident_id>/capture/', trigger_incident_capture, name='trigger-incident-capture'),
    path('captures/<int:capture_id>/image/', get_capture_image, name='capture-image'),
    path('captures/<int:capture_id>/thumbnail/', get_capture_thumbnail, name='capture-thumbnail'),
    
]

# ===== ROUTER REST FRAMEWORK =====
urlpatterns += [
    path('', include(router.urls)),
]

