import logging
from datetime import datetime
from rest_framework import viewsets, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from .models import Camera, Incident, Alert
from .serializers import CameraSerializer, IncidentSerializer, AlertSerializer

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
        
        # Parse le timestamp si c'est une string
        timestamp = timezone.now()
        if 'timestamp' in data:
            try:
                if isinstance(data['timestamp'], str):
                    # Support format ISO : "2024-01-15T10:30:00Z"
                    ts_str = data['timestamp'].replace('Z', '+00:00')
                    timestamp = datetime.fromisoformat(ts_str)
                    timestamp = timezone.make_aware(timestamp)
                else:
                    timestamp = data['timestamp']
            except Exception as e:
                logger.error(f"Erreur parsing timestamp : {e}")
                timestamp = timezone.now()
        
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
        
        return Response({
            "status": "success", 
            "incident_id": incident.id,
            "alert_id": alert.id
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