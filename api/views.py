import logging
from datetime import datetime
from rest_framework import viewsets, filters
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.authentication import SessionAuthentication
from django.utils import timezone
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import Camera, Incident, Alert, AIDetection, IncidentCapture, SystemConfig
from .serializers import CameraSerializer, IncidentSerializer, AlertSerializer, AIDetectionSerializer
from .yolo_service import yolo_service
from .chatbot_service import chatbot

logger = logging.getLogger(__name__)

class CameraViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour gérer les caméras.
    
    Permet de CRUD complet sur les caméras de surveillance.
    - **GET /api/cameras/**: Liste toutes les caméras
    - **POST /api/cameras/**: Créer une nouvelle caméra
    - **GET /api/cameras/{id}/**: Détails d'une caméra
    - **PUT/PATCH /api/cameras/{id}/**: Modifier une caméra
    - **DELETE /api/cameras/{id}/**: Supprimer une caméra
    
    Filtres disponibles: status
    Recherche: name, location, ip_address
    Tri: name, created_at
    
    **Authentification requise**: JWT Bearer token
    """
    queryset = Camera.objects.all()
    serializer_class = CameraSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status']
    search_fields = ['name', 'location', 'ip_address']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']

class IncidentViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour gérer les incidents de surveillance.
    
    Permet de gérer tous les incidents détectés par les caméras.
    - **GET /api/incidents/**: Liste tous les incidents
    - **POST /api/incidents/**: Créer un nouvel incident
    - **GET /api/incidents/{id}/**: Détails d'un incident
    - **PUT/PATCH /api/incidents/{id}/**: Modifier un incident
    - **DELETE /api/incidents/{id}/**: Supprimer un incident
    
    Filtres disponibles: incident_type, is_resolved, camera
    Recherche: camera__name, description
    Tri: timestamp, camera__name
    
    **Authentification requise**: JWT Bearer token
    """
    queryset = Incident.objects.all()
    serializer_class = IncidentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['incident_type', 'is_resolved', 'camera']
    search_fields = ['camera__name', 'description']
    ordering_fields = ['timestamp', 'camera__name']
    ordering = ['-timestamp']

class AlertViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour gérer les alertes de surveillance.
    
    Permet de gérer toutes les alertes générées par les incidents.
    - **GET /api/alerts/**: Liste toutes les alertes
    - **POST /api/alerts/**: Créer une nouvelle alerte
    - **GET /api/alerts/{id}/**: Détails d'une alerte
    - **PUT/PATCH /api/alerts/{id}/**: Modifier une alerte
    - **DELETE /api/alerts/{id}/**: Supprimer une alerte
    
    Filtres disponibles: alert_level, is_acknowledged, incident
    Recherche: incident__camera__name, message
    Tri: created_at, alert_level
    
    **Authentification requise**: JWT Bearer token
    """
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['alert_level', 'is_acknowledged', 'incident']
    search_fields = ['incident__camera__name', 'message']
    ordering_fields = ['created_at', 'alert_level']
    ordering = ['-created_at']

@swagger_auto_schema(
    method='post',
    operation_description='Webhook pour recevoir les détections de l\'IA Milestone. Crée automatiquement un incident et une alerte.',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['camera_id', 'detection_type', 'confidence', 'description'],
        properties={
            'camera_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='ID de la caméra'),
            'detection_type': openapi.Schema(type=openapi.TYPE_STRING, description='Type de détection: motion, intrusion, object, fire'),
            'confidence': openapi.Schema(type=openapi.TYPE_NUMBER, description='Niveau de confiance (0-1)'),
            'description': openapi.Schema(type=openapi.TYPE_STRING, description='Description de la détection'),
            'timestamp': openapi.Schema(type=openapi.TYPE_STRING, format=openapi.FORMAT_DATETIME, description='Timestamp ISO format (optionnel)')
        }
    ),
    responses={
        201: openapi.Response(
            description='Détection reçue avec succès',
            schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'status': openapi.Schema(type=openapi.TYPE_STRING),
                    'incident_id': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'alert_id': openapi.Schema(type=openapi.TYPE_INTEGER)
                }
            )
        ),
        400: 'Requête invalide',
        404: 'Caméra non trouvée',
        500: 'Erreur serveur'
    },
    tags=['IA']
)
@permission_classes([AllowAny])  # Webhook public
@api_view(['POST'])
def receive_ia_detection(request):
    """
    Webhook pour recevoir les détections de l'IA Milestone.
    
    Crée automatiquement un incident et une alerte basée sur le niveau de confiance.
    Accessible sans authentification pour permettre les appels externes.
    """
    logger.info("Réception d'une détection IA")
    
    try:
        data = request.data
        logger.info(f"Données reçues : {data}")
        
        # Validation des champs requis
        required_fields = ['camera_id', 'detection_type', 'confidence', 'description']
        for field in required_fields:
            if field not in data:
                logger.error(f"Champ manquant : {field}")
                return Response(
                    {"error": f"Champ manquant : {field}"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        # Trouver la caméra
        try:
            camera = Camera.objects.get(id=data['camera_id'])
            logger.info(f"Caméra trouvée : {camera.id}")
        except Camera.DoesNotExist:
            logger.error(f"Caméra non trouvée : ID {data['camera_id']}")
            return Response(
                {"error": "Caméra non trouvée"}, 
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Parse le timestamp si c'est une string - toujours utiliser timezone.now() pour éviter les problèmes
        timestamp = timezone.now()  # Par défaut, utiliser le timestamp actuel (timezone aware)
        if 'timestamp' in data:
            try:
                if isinstance(data['timestamp'], str):
                    # Support format ISO : "2024-01-15T10:30:00Z"
                    ts_str = data['timestamp'].replace('Z', '+00:00')
                    # Utiliser timezone.make_aware si nécessaire
                    if '+' in ts_str or ts_str.endswith('Z'):
                        # Déjà avec timezone
                        timestamp = datetime.fromisoformat(ts_str.replace('Z', '+00:00'))
                        if timezone.is_naive(timestamp):
                            timestamp = timezone.make_aware(timestamp)
                    else:
                        # Naive datetime, le rendre aware
                        timestamp = datetime.fromisoformat(ts_str)
                        timestamp = timezone.make_aware(timestamp, timezone=timezone.get_current_timezone())
                elif isinstance(data['timestamp'], datetime):
                    # Si c'est déjà un datetime, s'assurer qu'il est aware
                    timestamp = data['timestamp']
                    if timezone.is_naive(timestamp):
                        timestamp = timezone.make_aware(timestamp, timezone=timezone.get_current_timezone())
                else:
                    # Pour tout autre type, utiliser timezone.now()
                    timestamp = timezone.now()
            except Exception as e:
                logger.error(f"Erreur parsing timestamp : {e}, utilisation de timezone.now()")
                timestamp = timezone.now()  # Toujours utiliser timezone.now() en cas d'erreur
        
        # Validation confidence
        try:
            confidence = float(data['confidence'])
            if not (0 <= confidence <= 1):
                logger.error(f"Confidence invalide : {confidence}")
                return Response(
                    {"error": "La confiance doit être entre 0 et 1"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
        except (ValueError, TypeError) as e:
            logger.error(f"Erreur type confidence : {e}")
            return Response(
                {"error": "La confiance doit être un nombre"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Créer l'incident
        incident = Incident.objects.create(
            camera=camera,
            incident_type=data['detection_type'],
            description=f"Détection IA: {data['description']} (confiance: {confidence})",
            timestamp=timestamp
        )
        logger.info(f"Incident créé : ID {incident.id}")
        
        # Déterminer le niveau d'alerte basé sur la confiance
        if confidence > 0.9:
            alert_level = 'high'
        elif confidence > 0.7:
            alert_level = 'medium'
        else:
            alert_level = 'low'
        
        # Créer l'alerte
        alert = Alert.objects.create(
            incident=incident,
            alert_level=alert_level,
            message=f"Alerte IA: {data['description']}"
        )
        logger.info(f"Alerte créée : ID {alert.id}, niveau {alert_level}")
        
        # Déclencher la capture automatique en arrière-plan
        try:
            from .capture_service import capture_service
            import threading
            
            def capture_async():
                try:
                    # Préparer la source vidéo
                    video_source = None
                    if camera.ip_address == '127.0.0.1' or 'USB' in camera.name:
                        try:
                            import cv2
                            # Utiliser backend AUTO (pas CAP_DSHOW - incompatible)
                            video_source = cv2.VideoCapture(0)
                            if not video_source.isOpened():
                                video_source = None
                            else:
                                # Configurer pour USB
                                video_source.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                                video_source.set(cv2.CAP_PROP_FPS, 10)
                        except:
                            video_source = None
                    
                    if video_source is None:
                        # Créer une image de test
                        import numpy as np
                        import cv2
                        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
                        cv2.putText(test_frame, f"Incident {incident.id}", (200, 200),
                                   cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                        video_source = test_frame
                    
                    # Capturer la séquence
                    captures = capture_service.capture_incident_sequence(
                        incident.id,
                        video_source,
                        num_captures=5,
                        interval_seconds=0.5
                    )
                    
                    if captures:
                        logger.info(f"✅ {len(captures)} capture(s) créée(s) pour incident {incident.id}")
                    
                    if hasattr(video_source, 'release'):
                        video_source.release()
                except Exception as e:
                    logger.error(f"Erreur capture automatique: {e}")
            
            # Lancer la capture en arrière-plan
            thread = threading.Thread(target=capture_async)
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            logger.warning(f"Impossible de déclencher la capture automatique: {e}")
        
        # Déclencher la notification email en arrière-plan
        try:
            import time
            time.sleep(0.5)  # Délai court pour permettre au processus principal de continuer
            
            # Déclencher la notification email en arrière-plan
            from .email_notifier import trigger_email_notification
            trigger_email_notification(incident.id)
            logger.info(f"Notification email programmée pour incident {incident.id}")
        except Exception as e:
            logger.warning(f"Erreur programmation email: {str(e)}")
            # Ne pas bloquer si l'email échoue
        
        return Response({
            "status": "success", 
            "incident_id": incident.id,
            "alert_id": alert.id,
            "capture_triggered": True
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.exception(f"Erreur inattendue : {e}")
        return Response(
            {"error": f"Erreur serveur : {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@swagger_auto_schema(
    method='post',
    operation_description='Synchronise les caméras depuis Milestone XProtect. Crée ou met à jour les caméras par IP.',
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['cameras'],
        properties={
            'cameras': openapi.Schema(
                type=openapi.TYPE_ARRAY,
                items=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    required=['name', 'ip_address', 'location'],
                    properties={
                        'name': openapi.Schema(type=openapi.TYPE_STRING, description='Nom de la caméra'),
                        'ip_address': openapi.Schema(type=openapi.TYPE_STRING, description='Adresse IP'),
                        'location': openapi.Schema(type=openapi.TYPE_STRING, description='Emplacement'),
                        'status': openapi.Schema(type=openapi.TYPE_STRING, description='Statut: active ou inactive', default='active')
                    }
                )
            )
        }
    ),
    responses={
        200: openapi.Response(
            description='Synchronisation réussie',
            schema=openapi.Schema(
                type=openapi.TYPE_OBJECT,
                properties={
                    'status': openapi.Schema(type=openapi.TYPE_STRING),
                    'created': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'updated': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'total': openapi.Schema(type=openapi.TYPE_INTEGER),
                    'errors': openapi.Schema(type=openapi.TYPE_ARRAY, items=openapi.Schema(type=openapi.TYPE_STRING))
                }
            )
        ),
        400: 'Requête invalide',
        500: 'Erreur serveur'
    },
    tags=['Milestone']
)
@permission_classes([AllowAny])  # Webhook public
@api_view(['POST'])
def sync_milestone_cameras(request):
    """
    Synchronise les caméras depuis Milestone XProtect.
    
    Crée ou met à jour les caméras. L'IP est utilisée comme identifiant unique.
    Accessible sans authentification pour permettre les appels externes.
    """
    logger.info("Synchronisation des caméras depuis Milestone")
    
    try:
        data = request.data
        logger.info(f"Données reçues : {data}")
        
        if 'cameras' not in data:
            logger.error("Champ 'cameras' manquant")
            return Response(
                {"error": "Champ 'cameras' manquant"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        cameras_data = data['cameras']
        if not isinstance(cameras_data, list):
            logger.error("'cameras' doit être une liste")
            return Response(
                {"error": "'cameras' doit être une liste"}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        created_count = 0
        updated_count = 0
        errors = []
        
        for cam_data in cameras_data:
            try:
                # Champs requis
                required_fields = ['name', 'ip_address', 'location']
                for field in required_fields:
                    if field not in cam_data:
                        errors.append(f"Caméra invalide: champ '{field}' manquant")
                        continue
                
                # Essayer de trouver la caméra par IP (identifiant unique)
                camera, created = Camera.objects.get_or_create(
                    ip_address=cam_data['ip_address'],
                    defaults={
                        'name': cam_data['name'],
                        'location': cam_data['location'],
                        'status': cam_data.get('status', 'active')
                    }
                )
                
                if not created:
                    # Mettre à jour la caméra existante
                    camera.name = cam_data['name']
                    camera.location = cam_data['location']
                    camera.status = cam_data.get('status', camera.status)
                    camera.save()
                    updated_count += 1
                    logger.info(f"Caméra mise à jour : {camera.name}")
                else:
                    created_count += 1
                    logger.info(f"Caméra créée : {camera.name}")
                    
            except Exception as e:
                error_msg = f"Erreur lors du traitement de la caméra {cam_data.get('name', 'inconnue')}: {str(e)}"
                logger.error(error_msg)
                errors.append(error_msg)
        
        result = {
            "status": "success",
            "created": created_count,
            "updated": updated_count,
            "total": len(cameras_data),
            "errors": errors
        }
        
        logger.info(f"Synchronisation terminée : {created_count} créées, {updated_count} mises à jour")
        
        return Response(result, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur lors de la synchronisation : {e}")
        return Response(
            {"error": f"Erreur serveur : {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

# === ANALYTICS ENDPOINTS ===

@swagger_auto_schema(
    method='get',
    operation_description='Statistiques quotidiennes des incidents sur les dernières 30 jours (synchronisé)',
    tags=['Analytics']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def analytics_incidents_daily(request):
    """
    Retourne les statistiques quotidiennes des incidents pour les 30 derniers jours.
    Synchronisé avec l'intelligence contextuelle.
    """
    try:
        from django.db.models import Count
        from django.db.models.functions import TruncDay
        from datetime import timedelta
        
        days = int(request.query_params.get('days', 30))
        since = timezone.now() - timedelta(days=days)
        
        # Grouper par date avec TruncDay (plus fiable)
        daily_stats = Incident.objects.filter(
            timestamp__gte=since
        ).annotate(
            date=TruncDay('timestamp')
        ).values('date').annotate(
            count=Count('id'),
            resolved=Count('id', filter=Q(is_resolved=True)),
            active=Count('id', filter=Q(is_resolved=False))
        ).order_by('date')
        
        # Formater pour Chart.js
        labels = []
        data = []
        resolved_data = []
        active_data = []
        
        for stat in daily_stats:
            date_str = stat['date'].strftime('%Y-%m-%d') if stat['date'] else ''
            labels.append(date_str)
            data.append(stat['count'])
            resolved_data.append(stat['resolved'])
            active_data.append(stat['active'])
        
        # Ajouter les données d'intelligence contextuelle si disponibles
        try:
            from .models import HybridAnalysis
            intelligence_stats = HybridAnalysis.objects.filter(
                timestamp__gte=since
            ).annotate(
                date=TruncDay('timestamp')
            ).values('date').annotate(
                real_incidents=Count('id', filter=Q(is_real_incident=True)),
                false_positives=Count('id', filter=Q(is_real_incident=False))
            ).order_by('date')
            
            intelligence_labels = []
            real_data = []
            false_positive_data = []
            
            for stat in intelligence_stats:
                date_str = stat['date'].strftime('%Y-%m-%d') if stat['date'] else ''
                intelligence_labels.append(date_str)
                real_data.append(stat['real_incidents'])
                false_positive_data.append(stat['false_positives'])
        except Exception as e:
            logger.warning(f"Erreur récupération stats intelligence: {e}")
            intelligence_labels = []
            real_data = []
            false_positive_data = []
        
        return Response({
            'labels': labels,
            'data': data,
            'resolved': resolved_data,
            'active': active_data,
            'intelligence': {
                'labels': intelligence_labels,
                'real_incidents': real_data,
                'false_positives': false_positive_data
            },
            'synchronized': True,
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur analytics incidents daily : {e}")
        return Response(
            {"error": f"Erreur serveur : {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@swagger_auto_schema(
    method='get',
    operation_description='Répartition des incidents par type (synchronisé)',
    tags=['Analytics']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def analytics_incidents_by_type(request):
    """
    Retourne le nombre d'incidents par type (motion, intrusion, object, fire, other).
    Synchronisé avec l'intelligence contextuelle.
    """
    try:
        from django.db.models import Count
        from datetime import timedelta
        
        days = int(request.query_params.get('days', 30))
        since = timezone.now() - timedelta(days=days)
        
        stats = Incident.objects.filter(
            timestamp__gte=since
        ).values('incident_type').annotate(
            count=Count('id'),
            resolved=Count('id', filter=Q(is_resolved=True)),
            active=Count('id', filter=Q(is_resolved=False))
        ).order_by('-count')
        
        # Formater pour Chart.js
        labels = []
        data = []
        resolved_data = []
        active_data = []
        
        type_map = {
            'motion': 'Mouvement',
            'intrusion': 'Intrusion',
            'object': 'Objet',
            'fire': 'Feu',
            'other': 'Autre'
        }
        
        for stat in stats:
            labels.append(type_map.get(stat['incident_type'], stat['incident_type']))
            data.append(stat['count'])
            resolved_data.append(stat['resolved'])
            active_data.append(stat['active'])
        
        # Ajouter les données d'intelligence contextuelle
        try:
            from .models import HybridAnalysis
            intelligence_by_type = HybridAnalysis.objects.filter(
                timestamp__gte=since,
                is_real_incident=True
            ).extra(
                select={'incident_type': "CASE WHEN risk_level >= 8 THEN 'intrusion' WHEN risk_level >= 5 THEN 'object' ELSE 'motion' END"}
            ).values('incident_type').annotate(
                count=Count('id')
            )
            
            intelligence_data = {item['incident_type']: item['count'] for item in intelligence_by_type}
        except Exception as e:
            logger.warning(f"Erreur récupération intelligence par type: {e}")
            intelligence_data = {}
        
        return Response({
            'labels': labels,
            'data': data,
            'resolved': resolved_data,
            'active': active_data,
            'intelligence': intelligence_data,
            'synchronized': True,
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur analytics by type : {e}")
        return Response(
            {"error": f"Erreur serveur : {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@swagger_auto_schema(
    method='get',
    operation_description='Statut des caméras (en ligne/hors ligne)',
    tags=['Analytics']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def analytics_cameras_status(request):
    """
    Retourne le statut des caméras (actives/inactives).
    """
    try:
        from django.db.models import Count
        
        active_count = Camera.objects.filter(status='active').count()
        inactive_count = Camera.objects.filter(status__in=['inactive', 'maintenance']).count()
        total = Camera.objects.count()
        
        return Response({
            'active': active_count,
            'inactive': inactive_count,
            'total': total,
            'percentage': {
                'active': round((active_count / total * 100) if total > 0 else 0, 1),
                'inactive': round((inactive_count / total * 100) if total > 0 else 0, 1)
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur analytics cameras status : {e}")
        return Response(
            {"error": f"Erreur serveur : {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@swagger_auto_schema(
    method='get',
    operation_description='Métriques de performance du système (synchronisé)',
    tags=['Analytics']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def analytics_performance_metrics(request):
    """
    Retourne les métriques de performance synchronisées avec l'intelligence contextuelle.
    """
    try:
        from datetime import timedelta
        from django.db.models import Avg, Count
        
        # Incidents aujourd'hui
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        incidents_today = Incident.objects.filter(timestamp__gte=today_start).count()
        
        # Alertes actives
        active_alerts = Alert.objects.filter(incident__is_resolved=False).count()
        
        # Total incidents 30 jours
        thirty_days_ago = timezone.now() - timedelta(days=30)
        incidents_30d = Incident.objects.filter(timestamp__gte=thirty_days_ago).count()
        
        # Mouvements détectés sur 30 jours
        movements_30d = Incident.objects.filter(
            incident_type='motion',
            timestamp__gte=thirty_days_ago
        ).count()
        
        # Caméras actives
        active_cameras = Camera.objects.filter(status='active').count()
        total_cameras = Camera.objects.count()
        
        # Taux de détection (ratio caméras actives / total)
        detection_rate = round((active_cameras / total_cameras * 100) if total_cameras > 0 else 0, 1)
        
        # Taux de résolution
        total_incidents = Incident.objects.count()
        resolved_incidents = Incident.objects.filter(is_resolved=True).count()
        resolution_rate = round((resolved_incidents / total_incidents * 100) if total_incidents > 0 else 0, 1)
        
        # Métriques d'intelligence contextuelle
        try:
            from .models import HybridAnalysis
            intelligence_30d = HybridAnalysis.objects.filter(timestamp__gte=thirty_days_ago)
            total_analyses = intelligence_30d.count()
            real_incidents = intelligence_30d.filter(is_real_incident=True).count()
            false_positives = total_analyses - real_incidents
            
            intelligence_accuracy = round((real_incidents / total_analyses * 100) if total_analyses > 0 else 0, 1)
            false_positive_rate = round((false_positives / total_analyses * 100) if total_analyses > 0 else 0, 1)
        except Exception as e:
            logger.warning(f"Erreur récupération métriques intelligence: {e}")
            total_analyses = 0
            real_incidents = 0
            false_positives = 0
            intelligence_accuracy = 0
            false_positive_rate = 0
        
        return Response({
            'incidents_today': incidents_today,
            'active_alerts': active_alerts,
            'incidents_30d': incidents_30d,
            'movements_30d': movements_30d,
            'active_cameras': active_cameras,
            'total_cameras': total_cameras,
            'detection_rate': detection_rate,
            'availability_rate': round((active_cameras / total_cameras * 100) if total_cameras > 0 else 0, 1),
            'resolution_rate': resolution_rate,
            'total_incidents': total_incidents,
            'intelligence': {
                'total_analyses_30d': total_analyses,
                'real_incidents_30d': real_incidents,
                'false_positives_30d': false_positives,
                'accuracy_rate': intelligence_accuracy,
                'false_positive_rate': false_positive_rate
            },
            'synchronized': True,
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur analytics performance : {e}")
        return Response(
            {"error": f"Erreur serveur : {str(e)}"}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# ENDPOINT AJOUT WEBCAM RAPIDE
# ============================================================================

@swagger_auto_schema(
    method='post',
    operation_description='Ajoute rapidement une webcam USB au système',
    tags=['Caméras'],
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'name': openapi.Schema(type=openapi.TYPE_STRING, description='Nom de la webcam'),
            'location': openapi.Schema(type=openapi.TYPE_STRING, description='Emplacement'),
        },
        required=['name']
    )
)
@permission_classes([AllowAny])  # Permettre l'ajout sans authentification pour faciliter
@api_view(['POST'])
def add_webcam_quick(request):
    """
    Ajoute rapidement une webcam USB au système.
    
    Body:
    {
        "name": "Webcam PC",
        "location": "Bureau" (optionnel)
    }
    """
    try:
        name = request.data.get('name', 'Webcam PC').strip()
        location = request.data.get('location', 'Bureau').strip()
        
        if not name:
            return Response(
                {"error": "Le nom de la webcam est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier si une webcam existe déjà
        existing = Camera.objects.filter(ip_address='127.0.0.1').first()
        if existing:
            # Mettre à jour l'existante
            existing.name = name
            existing.location = location
            existing.status = 'active'
            existing.save()
            logger.info(f"Webcam mise à jour: {existing.id}")
            return Response({
                "message": "Webcam mise à jour avec succès",
                "camera": {
                    "id": existing.id,
                    "name": existing.name,
                    "location": existing.location,
                    "ip_address": existing.ip_address,
                    "status": existing.status
                }
            }, status=status.HTTP_200_OK)
        
        # Créer une nouvelle webcam
        webcam = Camera.objects.create(
            name=name,
            ip_address='127.0.0.1',
            location=location,
            status='active'
        )
        
        logger.info(f"Webcam créée: {webcam.id} - {webcam.name}")
        
        return Response({
            "message": "Webcam ajoutée avec succès",
            "camera": {
                "id": webcam.id,
                "name": webcam.name,
                "location": webcam.location,
                "ip_address": webcam.ip_address,
                "status": webcam.status
            }
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.exception(f"Erreur ajout webcam: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# ENDPOINTS YOLO ET CHATBOT
# ============================================================================

@swagger_auto_schema(
    method='post',
    operation_description="Analyse une image avec YOLO pour détecter des objets",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['image', 'camera_id'],
        properties={
            'image': openapi.Schema(type=openapi.TYPE_STRING, description='Image en base64'),
            'image_data': openapi.Schema(type=openapi.TYPE_STRING, description='Image en base64 (alternative)'),
            'camera_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='ID de la caméra'),
            'min_confidence': openapi.Schema(type=openapi.TYPE_NUMBER, description='Seuil de confiance minimum (0.0-1.0)'),
            'use_gemini_vision': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Utiliser Gemini Vision (optionnel)')
        }
    ),
    responses={200: 'Détections retournées avec succès', 400: 'Requête invalide', 500: 'Erreur serveur'}
)
@api_view(['POST'])
@permission_classes([AllowAny])  # Temporairement AllowAny pour test
def yolo_analyze_frame(request):
    """
    Analyse une frame avec YOLO (avec fallback si Gemini n'est pas disponible).
    
    POST /api/yolo/analyze/
    {
        "image_data": "base64_encoded_image",
        "camera_id": 1,
        "min_confidence": 0.5,
        // Gemini Vision non disponible - utilisation de YOLO seul
    }
    """
    try:
        # Vérifier d'abord si YOLO est disponible
        if not yolo_service.is_available():
            logger.error("Service YOLO non disponible")
            return Response(
                {
                    "error": "Service YOLO non disponible. Installez ultralytics: pip install ultralytics",
                    "success": False
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        image_data = None
        camera_id = request.data.get('camera_id')
        min_confidence = float(request.data.get('min_confidence', 0.5))
        # Gemini Vision non utilisé - supprimé
        
        # Récupérer l'image
        if 'image' in request.FILES:
            image_data = request.FILES['image'].read()
        elif 'image_data' in request.data:
            image_data_str = request.data['image_data']
            if image_data_str.startswith('data:image'):
                image_data_str = image_data_str.split(',')[1]
            import base64
            image_data = base64.b64decode(image_data_str)
        elif 'image' in request.data:
            # Support pour le format legacy
            image_data_str = request.data['image']
            if ',' in image_data_str:
                image_data_str = image_data_str.split(',')[1]
            import base64
            image_data = base64.b64decode(image_data_str)
        else:
            return Response(
                {"error": "image_data, image (base64) ou fichier image requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not camera_id:
            return Response(
                {"error": "camera_id requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier que la caméra existe
        try:
            camera = Camera.objects.get(id=camera_id)
        except Camera.DoesNotExist:
            return Response(
                {"error": f"Caméra {camera_id} introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Utiliser YOLO seul (Gemini Vision supprimé)
        
        # Utiliser YOLO seul (méthode fiable)
        detections = yolo_service.analyze_frame(image_data, camera_id, min_confidence)
        
        return Response({
            'success': True,
            'detections': detections,
            'count': len(detections),
            'camera_id': camera_id,
            'camera_name': camera.name,
            'method': 'yolo_only'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur analyse YOLO: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([AllowAny])  # Legacy - garder pour compatibilité
def yolo_analyze_frame_legacy(request):
    """
    Analyse une image avec YOLO pour détecter des objets.
    
    POST /api/yolo/analyze/
    {
        "image": "base64_encoded_image",
        "camera_id": 1,
        "min_confidence": 0.5
    }
    """
    try:
        if not yolo_service.is_available():
            logger.error("Service YOLO non disponible")
            return Response(
                {
                    "error": "Service YOLO non disponible. Installez ultralytics: pip install ultralytics",
                    "success": False
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        image_data = request.data.get('image')
        camera_id = request.data.get('camera_id')
        min_confidence = float(request.data.get('min_confidence', 0.5))
        
        if not image_data or not camera_id:
            return Response(
                {"error": "Paramètres manquants: 'image' et 'camera_id' requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Décoder l'image base64
        import base64
        try:
            if ',' in image_data:
                image_data = image_data.split(',')[1]  # Enlever le préfixe data:image/...
            image_bytes = base64.b64decode(image_data)
        except Exception as e:
            return Response(
                {"error": f"Erreur décodage image: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Vérifier que la caméra existe
        try:
            camera = Camera.objects.get(id=camera_id)
        except Camera.DoesNotExist:
            return Response(
                {"error": f"Caméra {camera_id} introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Analyser l'image
        detections = yolo_service.analyze_frame(image_bytes, camera_id, min_confidence)
        
        return Response({
            'success': True,
            'detections': detections,
            'count': len(detections),
            'camera_id': camera_id,
            'camera_name': camera.name
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur analyse YOLO: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description="Récupère les statistiques des détections YOLO",
    manual_parameters=[
        openapi.Parameter('camera_id', openapi.IN_QUERY, description="ID de la caméra (optionnel)", type=openapi.TYPE_INTEGER),
        openapi.Parameter('hours', openapi.IN_QUERY, description="Nombre d'heures à considérer", type=openapi.TYPE_INTEGER)
    ],
    responses={200: 'Statistiques retournées avec succès'}
)
@api_view(['GET'])
@permission_classes([AllowAny])  # Temporairement AllowAny pour test
def yolo_detection_stats(request):
    """
    Récupère les statistiques des détections YOLO.
    
    GET /api/yolo/stats/?camera_id=1&hours=24
    """
    try:
        camera_id = request.query_params.get('camera_id')
        hours = int(request.query_params.get('hours', 24))
        
        if camera_id:
            camera_id = int(camera_id)
        
        stats = yolo_service.get_detection_stats(camera_id, hours)
        
        return Response(stats, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur stats YOLO: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description="Récupère les détections récentes",
    manual_parameters=[
        openapi.Parameter('camera_id', openapi.IN_QUERY, description="ID de la caméra (optionnel)", type=openapi.TYPE_INTEGER),
        openapi.Parameter('limit', openapi.IN_QUERY, description="Nombre de détections à retourner", type=openapi.TYPE_INTEGER)
    ],
    responses={200: 'Détections retournées avec succès'}
)
@api_view(['GET'])
@permission_classes([AllowAny])  # Temporairement AllowAny pour test
def yolo_recent_detections(request):
    """
    Récupère les détections récentes.
    
    GET /api/yolo/detections/?camera_id=1&limit=20
    """
    try:
        camera_id = request.query_params.get('camera_id')
        limit = int(request.query_params.get('limit', 20))
        
        if camera_id:
            camera_id = int(camera_id)
        
        detections = yolo_service.get_recent_detections(camera_id, limit)
        
        return Response({
            'detections': detections,
            'count': len(detections)
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur détections récentes: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='post',
    operation_description="Chat avec le chatbot intelligent amélioré",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['message'],
        properties={
            'message': openapi.Schema(type=openapi.TYPE_STRING, description='Message de l\'utilisateur'),
            'conversation_id': openapi.Schema(type=openapi.TYPE_STRING, description='ID de conversation (optionnel)')
        }
    ),
    responses={200: 'Réponse du chatbot retournée avec succès'}
)
@api_view(['POST'])
@permission_classes([AllowAny])
def chat_with_bot(request):
    """
    Chat avec le chatbot conversationnel intelligent amélioré.
    
    POST /api/chatbot/chat/
    {
        "message": "Quoi de neuf ?" ou "Ça va ?" ou "Montre les alertes",
        "conversation_id": "optional_session_id"
    }
    
    Le chatbot comprend le langage naturel avec mémoire conversationnelle :
    - "Quoi de neuf ?" → Résumé des derniers incidents
    - "Ça va ?" → Statut global du système
    - "Montre les alertes" → Liste des alertes actives
    - "Analytics" → Données analytiques du dashboard
    - Réponses contextuelles basées sur la conversation précédente
    """
    try:
        from .chatbot_service import chatbot
        
        user_message = request.data.get('message', '').strip()
        
        if not user_message:
            return Response(
                {"error": "Le message est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Récupérer le contexte de conversation si disponible
        conversation_id = request.data.get('conversation_id')
        conversation_context = None
        if conversation_id:
            # Récupérer l'historique depuis la base de données
            try:
                from .models import ChatConversation
                recent_conversations = ChatConversation.objects.filter(
                    user=request.user if request.user.is_authenticated else None
                ).order_by('-timestamp')[:5]
                conversation_context = [
                    {
                        'role': 'user',
                        'message': conv.user_message,
                        'timestamp': conv.timestamp
                    }
                    for conv in recent_conversations
                ]
            except Exception as e:
                logger.warning(f"Erreur récupération contexte: {e}")
        
        # Utiliser le chatbot amélioré avec mémoire
        user_id = request.user.id if request.user.is_authenticated else None
        response = chatbot.process_query(
            user_message=user_message,
            user_id=user_id,
            conversation_context=conversation_context
        )
        
        # Sauvegarder la conversation si l'utilisateur est authentifié
        if request.user.is_authenticated:
            try:
                from .models import ChatConversation
                ChatConversation.objects.create(
                    user=request.user,
                    user_message=user_message,
                    bot_response=response.get('response', ''),
                    intent=response.get('type', 'general'),
                    context_snapshot=response.get('data', {})
                )
            except Exception as e:
                logger.warning(f"Erreur sauvegarde conversation: {e}")
        
        return Response({
            'success': True,
            'response': response.get('response', ''),
            'type': response.get('type', 'general'),
            'data': response.get('data', {}),
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur chatbot: {e}")
        return Response(
            {
                "error": f"Erreur serveur: {str(e)}",
                "response": "Désolé, une erreur s'est produite. Veuillez réessayer."
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


class AIDetectionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet pour consulter les détections IA.
    """
    queryset = AIDetection.objects.all()
    serializer_class = AIDetectionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['camera', 'detection_type']
    search_fields = ['detection_type']
    ordering_fields = ['timestamp', 'confidence']
    ordering = ['-timestamp']


# ============================================================================
# ENDPOINTS DASHBOARD STATISTIQUES
# ============================================================================

@swagger_auto_schema(
    method='get',
    operation_description='Statistiques globales pour le dashboard principal',
    tags=['Dashboard']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def dashboard_stats(request):
    """
    Statistiques globales pour le dashboard.
    
    GET /api/dashboard/stats/
    
    Retourne:
    - cameras_online: Nombre de caméras en ligne
    - total_incidents_today: Nombre d'incidents aujourd'hui
    - active_alerts: Nombre d'alertes actives
    - yolo_detections_24h: Nombre de détections YOLO sur 24h
    """
    try:
        from django.db.models import Count
        from datetime import timedelta
        
        # Caméras en ligne
        cameras_online = Camera.objects.filter(status='active').count()
        total_cameras = Camera.objects.count()
        
        # Incidents aujourd'hui
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        total_incidents_today = Incident.objects.filter(
            timestamp__gte=today_start
        ).count()
        
        # Alertes actives
        active_alerts = Alert.objects.filter(incident__is_resolved=False).count()
        
        # Détections YOLO sur 24h
        last_24h = timezone.now() - timedelta(hours=24)
        yolo_detections_24h = AIDetection.objects.filter(
            timestamp__gte=last_24h
        ).count()
        
        # Incidents résolus aujourd'hui
        resolved_today = Incident.objects.filter(
            is_resolved=True,
            timestamp__gte=today_start
        ).count()
        
        # Incidents actifs
        active_incidents = Incident.objects.filter(is_resolved=False).count()
        
        return Response({
            'cameras_online': cameras_online,
            'total_cameras': total_cameras,
            'total_incidents_today': total_incidents_today,
            'resolved_incidents_today': resolved_today,
            'active_incidents': active_incidents,
            'active_alerts': active_alerts,
            'yolo_detections_24h': yolo_detections_24h,
            'synchronized': True,
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur dashboard_stats: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description='Timeline des incidents pour les graphiques (7 derniers jours)',
    tags=['Dashboard']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def incident_timeline(request):
    """
    Timeline des incidents pour les graphiques.
    
    GET /api/dashboard/timeline/?days=7
    
    Retourne une liste d'objets avec:
    - date: Date au format YYYY-MM-DD
    - count: Nombre d'incidents ce jour
    - resolved: Nombre d'incidents résolus
    - active: Nombre d'incidents actifs
    """
    try:
        from django.db.models import Count
        from django.db.models.functions import TruncDay
        from datetime import timedelta
        
        days = int(request.query_params.get('days', 7))
        since = timezone.now() - timedelta(days=days)
        
        # Grouper par date
        incidents = Incident.objects.filter(
            timestamp__gte=since
        ).annotate(
            date=TruncDay('timestamp')
        ).values('date').annotate(
            count=Count('id'),
            resolved=Count('id', filter=Q(is_resolved=True)),
            active=Count('id', filter=Q(is_resolved=False))
        ).order_by('date')
        
        # Formater pour le frontend
        timeline = []
        for item in incidents:
            timeline.append({
                'date': item['date'].strftime('%Y-%m-%d') if item['date'] else '',
                'count': item['count'],
                'resolved': item['resolved'],
                'active': item['active']
            })
        
        return Response({
            'timeline': timeline,
            'days': days,
            'synchronized': True,
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur incident_timeline: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description='Analytiques des détections YOLO (24 dernières heures)',
    tags=['Dashboard']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def detection_analytics(request):
    """
    Analytiques des détections YOLO.
    
    GET /api/dashboard/detections/?hours=24
    
    Retourne une liste d'objets avec:
    - detection_type: Type de détection (person, bag, etc.)
    - total: Nombre total de détections
    - avg_confidence: Confiance moyenne
    """
    try:
        from django.db.models import Count, Avg, Max, Min
        from datetime import timedelta
        
        hours = int(request.query_params.get('hours', 24))
        since = timezone.now() - timedelta(hours=hours)
        
        # Grouper par type de détection
        analytics = AIDetection.objects.filter(
            timestamp__gte=since
        ).values('detection_type').annotate(
            total=Count('id'),
            avg_confidence=Avg('confidence'),
            max_confidence=Max('confidence'),
            min_confidence=Min('confidence')
        ).order_by('-total')
        
        # Formater pour le frontend
        result = []
        for item in analytics:
            result.append({
                'detection_type': item['detection_type'],
                'total': item['total'],
                'avg_confidence': round(float(item['avg_confidence'] or 0), 2),
                'max_confidence': round(float(item['max_confidence'] or 0), 2),
                'min_confidence': round(float(item['min_confidence'] or 0), 2)
            })
        
        return Response({
            'analytics': result,
            'hours': hours,
            'total_detections': sum(item['total'] for item in result),
            'synchronized': True,
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur detection_analytics: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# ENDPOINTS CAPTURES D'INCIDENTS
# ============================================================================

@swagger_auto_schema(
    method='get',
    operation_description='Récupère toutes les captures d\'un incident',
    tags=['Captures']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def get_incident_captures(request, incident_id):
    """
    Récupère toutes les captures d'un incident.
    
    GET /api/incidents/{incident_id}/captures/
    
    Retourne une liste de captures avec:
    - id: ID de la capture
    - sequence_number: Numéro dans la séquence (1-5)
    - timestamp: Horodatage
    - image_url: URL de l'image complète
    - thumbnail_url: URL de la miniature
    - detections: Liste des détections YOLO
    - has_detections: Booléen
    """
    try:
        from .models import IncidentCapture
        from django.shortcuts import get_object_or_404
        from .models import Incident
        
        # OPTIMISATION : Vérifier que l'incident existe avec select_related
        incident = get_object_or_404(Incident.objects.select_related('camera'), id=incident_id)
        
        # OPTIMISATION : Récupérer les captures avec only() pour ne charger que les champs nécessaires
        # Limiter à 20 captures max pour éviter les surcharges
        captures = IncidentCapture.objects.filter(incident_id=incident_id).only(
            'id', 'sequence_number', 'timestamp', 'detection_overlay', 
            'has_detections', 'detection_count'
        ).order_by('sequence_number')[:20]  # Limite à 20 captures max
        
        # OPTIMISATION : Utiliser une liste en compréhension pour plus de performance
        response_data = [
            {
                'id': capture.id,
                'sequence_number': capture.sequence_number,
                'timestamp': capture.timestamp.isoformat(),
                'image_url': f"/api/captures/{capture.id}/image/",
                'thumbnail_url': f"/api/captures/{capture.id}/thumbnail/",
                'detections': capture.detection_overlay.get('detections', []) if capture.detection_overlay else [],
                'has_detections': capture.has_detections,
                'detection_count': capture.detection_count,
                'total_detections': capture.detection_overlay.get('total_detections', 0) if capture.detection_overlay else 0
            }
            for capture in captures
        ]
        
        return Response({
            'incident_id': incident_id,
            'captures': response_data,
            'total_captures': len(response_data),
            'has_captures': len(response_data) > 0
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur get_incident_captures: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description='Retourne l\'image d\'une capture (original ou thumbnail)',
    tags=['Captures']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def get_capture_image(request, capture_id):
    """
    Retourne l'image d'une capture.
    
    GET /api/captures/{capture_id}/image/?size=original|thumbnail
    
    Args:
        size: 'original' (défaut) ou 'thumbnail'
    """
    try:
        from .models import IncidentCapture
        from django.shortcuts import get_object_or_404
        from django.http import HttpResponse
        import base64
        import cv2
        import numpy as np
        
        capture = get_object_or_404(IncidentCapture, id=capture_id)
        size = request.query_params.get('size', 'original')
        
        # Décoder l'image base64
        try:
            image_data = base64.b64decode(capture.image_data)
        except Exception as e:
            logger.error(f"❌ ERREUR décodage base64: {e}")
            return Response(
                {"error": f"ERREUR: Impossible de décoder l'image - {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        if size == 'thumbnail':
            # Créer une miniature
            try:
                nparr = np.frombuffer(image_data, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if img is not None:
                    # Redimensionner à 200x200 max
                    height, width = img.shape[:2]
                    max_size = 200
                    if width > height:
                        new_width = max_size
                        new_height = int(height * (max_size / width))
                    else:
                        new_height = max_size
                        new_width = int(width * (max_size / height))
                    
                    thumbnail = cv2.resize(img, (new_width, new_height))
                    _, buffer = cv2.imencode('.jpg', thumbnail, [cv2.IMWRITE_JPEG_QUALITY, 85])
                    image_data = buffer.tobytes()
            except Exception as e:
                logger.warning(f"⚠️ Erreur création miniature: {e}, utilisation image originale")
                # Utiliser l'image originale si la miniature échoue
        
        return HttpResponse(image_data, content_type='image/jpeg')
        
    except Exception as e:
        logger.exception(f"❌ ERREUR get_capture_image: {e}")
        return Response(
            {"error": f"ERREUR serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description='Retourne la miniature d\'une capture',
    tags=['Captures']
)
@permission_classes([AllowAny])
@api_view(['GET'])
def get_capture_thumbnail(request, capture_id):
    """
    Retourne la miniature d'une capture (redirige vers get_capture_image avec size=thumbnail).
    
    GET /api/captures/{capture_id}/thumbnail/
    """
    try:
        # Utiliser get_capture_image avec size=thumbnail
        # Créer une copie de la requête avec le paramètre size
        from django.http import QueryDict
        from django.http import HttpRequest
        
        # Créer un nouveau HttpRequest avec les paramètres modifiés
        http_request = HttpRequest()
        http_request.method = 'GET'
        http_request.user = request.user
        http_request.META = request.META.copy()
        
        # Créer un QueryDict mutable avec size=thumbnail
        query_dict = QueryDict(mutable=True)
        query_dict.update(request.GET)
        query_dict['size'] = 'thumbnail'
        http_request.GET = query_dict
        
        # Appeler get_capture_image avec la nouvelle requête
        return get_capture_image(http_request, capture_id)
        
    except Exception as e:
        logger.exception(f"❌ ERREUR get_capture_thumbnail: {e}")
        return Response(
            {"error": f"ERREUR: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='post',
    operation_description='Réinitialise la caméra USB (force release)',
    tags=['Caméra']
)
@permission_classes([AllowAny])
@api_view(['POST'])
def reset_camera(request):
    """
    Force la réinitialisation complète de la caméra USB.
    
    POST /api/camera/reset/
    """
    try:
        import cv2
        import time
        
        logger.info("🔄 Réinitialisation forcée de la caméra...")
        
        # 1. Attendre
        time.sleep(1.0)
        
        # 2. Tester avec backend AUTO (pas CAP_DSHOW)
        test_camera = cv2.VideoCapture(0)
        status = test_camera.isOpened()
        if status:
            test_camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            test_camera.set(cv2.CAP_PROP_FPS, 10)
        test_camera.release()
        
        logger.info(f"🔓 Caméra USB réinitialisée - Disponible: {status}")
        
        return Response({
            "status": "reset_completed",
            "camera_available": status,
            "message": "Caméra réinitialisée (backend AUTO)"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"❌ ERREUR reset_camera: {e}")
        return Response({
            "status": "error",
            "message": f"Erreur lors de la réinitialisation: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@swagger_auto_schema(
    method='post',
    operation_description='Déclenche une capture automatique pour un incident existant',
    tags=['Captures']
)
@permission_classes([AllowAny])
@api_view(['POST'])
def trigger_incident_capture(request, incident_id):
    """
    Déclenche une capture automatique pour un incident existant.
    
    POST /api/incidents/{incident_id}/capture/
    {
        "num_captures": 5,
        "interval_seconds": 0.5
    }
    """
    try:
        from .models import Incident
        from .capture_service import capture_service
        from django.shortcuts import get_object_or_404
        
        incident = get_object_or_404(Incident, id=incident_id)
        num_captures = int(request.data.get('num_captures', 5))
        interval_seconds = float(request.data.get('interval_seconds', 0.5))
        
        # Vérifier si des captures existent déjà
        existing_captures = incident.captures.count()
        if existing_captures > 0:
            return Response({
                'message': f'Cet incident a déjà {existing_captures} capture(s). Utilisez /captures/ pour les voir.',
                'existing_captures': existing_captures
            }, status=status.HTTP_200_OK)
        
        # Pour une vraie implémentation, récupérer le flux vidéo de la caméra
        # Ici on simule avec une image de test
        import numpy as np
        import cv2
        
        # Essayer d'ouvrir le flux de la caméra si possible
        camera = incident.camera
        video_source = None
        
        # Si c'est une caméra USB (IP 127.0.0.1), essayer d'ouvrir
        if camera.ip_address == '127.0.0.1' or 'USB' in camera.name:
            try:
                # Essayer d'ouvrir la caméra par index (0 = première caméra USB) - backend AUTO
                video_source = cv2.VideoCapture(0)
                if not video_source.isOpened():
                    video_source = None
                else:
                    # Configurer pour USB
                    video_source.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                    video_source.set(cv2.CAP_PROP_FPS, 10)
            except:
                video_source = None
        
        # Si pas de source vidéo, utiliser une image de test
        if video_source is None:
            test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
            # Ajouter du texte pour indiquer que c'est un test
            cv2.putText(test_frame, 'Test Capture', (200, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            video_source = test_frame
        
        # Capturer la séquence
        captures = capture_service.capture_incident_sequence(
            incident.id,
            video_source,
            num_captures=num_captures,
            interval_seconds=interval_seconds
        )
        
        if video_source and hasattr(video_source, 'release'):
            video_source.release()
        
        return Response({
            'success': True,
            'incident_id': incident.id,
            'captures_created': len(captures),
            'capture_ids': [c.id for c in captures],
            'message': f'{len(captures)} capture(s) créée(s) pour l\'incident'
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.exception(f"Erreur trigger_incident_capture: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# ============================================================================
# ENDPOINT NETTOYAGE INCIDENTS
# ============================================================================

@swagger_auto_schema(
    method='post',
    operation_description='Nettoie les incidents (supprime tous ou seulement les résolus)',
    tags=['Incidents'],
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'delete_all': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Si True, supprime tous les incidents. Si False, supprime seulement les résolus.', default=False)
        }
    )
)
@authentication_classes([])
@permission_classes([AllowAny])
@api_view(['POST'])
def cleanup_incidents(request):
    """
    Nettoie les incidents de la base de données.
    
    POST /api/incidents/cleanup/
    Body: {"delete_all": false}  # false = seulement résolus, true = tous
    
    Retourne le nombre d'incidents supprimés.
    """
    try:
        delete_all = request.data.get('delete_all', False)
        
        if delete_all:
            # Supprimer tous les incidents et leurs captures associées
            count_captures = IncidentCapture.objects.count()
            count_incidents = Incident.objects.count()
            
            # Supprimer d'abord les captures (pour éviter les erreurs de clé étrangère)
            IncidentCapture.objects.all().delete()
            # Puis supprimer les incidents
            Incident.objects.all().delete()
            
            logger.info(f"🧹 Nettoyage complet: {count_incidents} incidents et {count_captures} captures supprimés")
            
            return Response({
                "status": "success",
                "message": f"{count_incidents} incident(s) et {count_captures} capture(s) supprimé(s)",
                "incidents_deleted": count_incidents,
                "captures_deleted": count_captures
            }, status=200)
        else:
            # Supprimer seulement les incidents résolus
            resolved_incidents = Incident.objects.filter(is_resolved=True)
            count_incidents = resolved_incidents.count()
            
            # Supprimer les captures associées
            incident_ids = list(resolved_incidents.values_list('id', flat=True))
            count_captures = IncidentCapture.objects.filter(incident_id__in=incident_ids).count()
            IncidentCapture.objects.filter(incident_id__in=incident_ids).delete()
            
            # Supprimer les incidents résolus
            resolved_incidents.delete()
            
            logger.info(f"🧹 Nettoyage partiel: {count_incidents} incidents résolus et {count_captures} captures supprimés")
            
            return Response({
                "status": "success",
                "message": f"{count_incidents} incident(s) résolu(s) et {count_captures} capture(s) supprimé(s)",
                "incidents_deleted": count_incidents,
                "captures_deleted": count_captures
            }, status=200)
            
    except Exception as e:
        logger.exception(f"❌ ERREUR cleanup_incidents: {e}")
        import traceback
        return Response({
            "status": "error",
            "message": f"Erreur lors du nettoyage: {str(e)}",
            "traceback": traceback.format_exc()
        }, status=500)


@swagger_auto_schema(
    method='post',
    operation_description='Marque un incident comme résolu',
    tags=['Incidents']
)
@permission_classes([AllowAny])
@api_view(['POST'])
def resolve_incident(request, incident_id):
    """
    Marque un incident comme résolu.
    
    POST /api/incidents/{incident_id}/resolve/
    """
    try:
        from .models import Incident
        
        try:
            incident = Incident.objects.get(id=incident_id)
        except Incident.DoesNotExist:
            return Response({
                "status": "error",
                "message": f"Incident {incident_id} non trouvé"
            }, status=404)
        
        if incident.is_resolved:
            return Response({
                "status": "warning",
                "message": f"L'incident {incident_id} est déjà résolu"
            }, status=200)
        
        incident.is_resolved = True
        incident.save()
        
        logger.info(f"Incident {incident_id} marqué comme résolu")
        
        return Response({
            "status": "success",
            "message": f"Incident {incident_id} marqué comme résolu",
            "incident_id": incident_id
        }, status=200)
        
    except Exception as e:
        logger.exception(f"❌ ERREUR resolve_incident: {e}")
        import traceback
        return Response({
            "status": "error",
            "message": f"Erreur lors de la résolution: {str(e)}",
            "traceback": traceback.format_exc()
        }, status=500)


@swagger_auto_schema(
    method='delete',
    operation_description='Supprime un incident',
    tags=['Incidents']
)
@permission_classes([AllowAny])
@api_view(['DELETE'])
def delete_incident(request, incident_id):
    """
    Supprime un incident.
    
    DELETE /api/incidents/{incident_id}/delete/
    """
    try:
        from .models import Incident
        
        try:
            incident = Incident.objects.get(id=incident_id)
        except Incident.DoesNotExist:
            return Response({
                "status": "error",
                "message": f"Incident {incident_id} non trouvé"
            }, status=404)
        
        incident_id_to_delete = incident.id
        incident.delete()
        
        logger.info(f"Incident {incident_id_to_delete} supprimé")
        
        return Response({
            "status": "success",
            "message": f"Incident {incident_id_to_delete} supprimé avec succès",
            "incident_id": incident_id_to_delete
        }, status=200)
        
    except Exception as e:
        logger.exception(f"❌ ERREUR delete_incident: {e}")
        import traceback
        return Response({
            "status": "error",
            "message": f"Erreur lors de la suppression: {str(e)}",
            "traceback": traceback.format_exc()
        }, status=500)


# ==================== CONFIGURATION SYSTÈME ====================

@swagger_auto_schema(
    method='get',
    operation_description='Récupère toutes les configurations système',
    tags=['Configuration']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def get_system_config(request):
    """Récupère toutes les configurations système"""
    try:
        configs = SystemConfig.objects.all()
        result = {}
        for config in configs:
            result[config.key] = config.get_value()
        
        return Response({
            "success": True,
            "config": result
        }, status=200)
    except Exception as e:
        logger.exception(f"❌ ERREUR get_system_config: {e}")
        return Response({
            "success": False,
            "message": str(e)
        }, status=500)


@swagger_auto_schema(
    method='post',
    operation_description='Met à jour une configuration système',
    tags=['Configuration'],
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'key': openapi.Schema(type=openapi.TYPE_STRING, description='Clé de configuration'),
            'value': openapi.Schema(type=openapi.TYPE_STRING, description='Valeur'),
            'value_type': openapi.Schema(type=openapi.TYPE_STRING, description='Type (string, boolean, integer, json)'),
        },
        required=['key', 'value']
    )
)
@api_view(['POST'])
@permission_classes([AllowAny])
def update_system_config(request):
    """Met à jour une configuration système"""
    try:
        key = request.data.get('key')
        value = request.data.get('value')
        value_type = request.data.get('value_type', 'string')
        description = request.data.get('description', '')
        
        if not key:
            return Response({
                "success": False,
                "message": "Clé de configuration manquante"
            }, status=400)
        
        config = SystemConfig.set_config(key, value, value_type, description)
        
        
        return Response({
            "success": True,
            "message": f"Configuration '{key}' mise à jour",
            "config": {
                "key": config.key,
                "value": config.get_value(),
                "value_type": config.value_type
            }
        }, status=200)
    except Exception as e:
        logger.exception(f"❌ ERREUR update_system_config: {e}")
        return Response({
            "success": False,
            "message": str(e)
        }, status=500)


@swagger_auto_schema(
    method='get',
    operation_description='Récupère la liste des caméras avec leur statut',
    tags=['Configuration']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def get_cameras_config(request):
    """Récupère la liste des caméras avec leur statut"""
    try:
        cameras = Camera.objects.all()
        result = []
        for camera in cameras:
            result.append({
                "id": camera.id,
                "name": camera.name,
                "ip_address": camera.ip_address or "",
                "location": camera.location,
                "status": camera.status,
                "is_active": camera.is_active,
                "created_at": camera.created_at.isoformat() if camera.created_at else None
            })
        
        return Response({
            "success": True,
            "cameras": result
        }, status=200)
    except Exception as e:
        logger.exception(f"❌ ERREUR get_cameras_config: {e}")
        return Response({
            "success": False,
            "message": str(e)
        }, status=500)


@swagger_auto_schema(
    method='post',
    operation_description='Met à jour le statut d\'une caméra',
    tags=['Configuration'],
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'camera_id': openapi.Schema(type=openapi.TYPE_INTEGER, description='ID de la caméra'),
            'is_active': openapi.Schema(type=openapi.TYPE_BOOLEAN, description='Activer/désactiver'),
        },
        required=['camera_id', 'is_active']
    )
)
@api_view(['POST'])
@permission_classes([AllowAny])
def update_camera_status(request):
    """Met à jour le statut d'une caméra"""
    try:
        camera_id = request.data.get('camera_id')
        is_active = request.data.get('is_active')
        
        if camera_id is None or is_active is None:
            return Response({
                "success": False,
                "message": "camera_id et is_active sont requis"
            }, status=400)
        
        try:
            camera = Camera.objects.get(id=camera_id)
            camera.is_active = bool(is_active)
            camera.status = 'active' if is_active else 'inactive'
            camera.save()
            
            return Response({
                "success": True,
                "message": f"Caméra '{camera.name}' {'activée' if is_active else 'désactivée'}",
                "camera": {
                    "id": camera.id,
                    "name": camera.name,
                    "is_active": camera.is_active,
                    "status": camera.status
                }
            }, status=200)
        except Camera.DoesNotExist:
            return Response({
                "success": False,
                "message": f"Caméra #{camera_id} introuvable"
            }, status=404)
    except Exception as e:
        logger.exception(f"❌ ERREUR update_camera_status: {e}")
        return Response({
            "success": False,
            "message": str(e)
        }, status=500)


@swagger_auto_schema(
    method='post',
    operation_description='Ajoute une nouvelle caméra',
    tags=['Configuration'],
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        properties={
            'name': openapi.Schema(type=openapi.TYPE_STRING, description='Nom de la caméra'),
            'ip_address': openapi.Schema(type=openapi.TYPE_STRING, description='Adresse IP'),
            'location': openapi.Schema(type=openapi.TYPE_STRING, description='Localisation'),
        },
        required=['name', 'location']
    )
)
@api_view(['POST'])
@permission_classes([AllowAny])
def add_camera(request):
    """Ajoute une nouvelle caméra"""
    try:
        name = request.data.get('name')
        ip_address = request.data.get('ip_address', '')
        location = request.data.get('location')
        
        if not name or not location:
            return Response({
                "success": False,
                "message": "name et location sont requis"
            }, status=400)
        
        camera = Camera.objects.create(
            name=name,
            ip_address=ip_address if ip_address else None,
            location=location,
            status='active',
            is_active=True
        )
        
        return Response({
            "success": True,
            "message": f"Caméra '{name}' ajoutée avec succès",
            "camera": {
                "id": camera.id,
                "name": camera.name,
                "ip_address": camera.ip_address,
                "location": camera.location,
                "status": camera.status,
                "is_active": camera.is_active
            }
        }, status=201)
    except Exception as e:
        logger.exception(f"❌ ERREUR add_camera: {e}")
        return Response({
            "success": False,
            "message": str(e)
        }, status=500)
