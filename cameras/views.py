"""
Vues pour la gestion des caméras et personnes autorisées
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from django.db.models import Count, Q
from django.utils import timezone
from datetime import timedelta
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi

from .models import Camera, AuthorizedPerson, FaceEncoding, AccessAttempt
from .serializers import (
    AuthorizedPersonSerializer, 
    FaceEncodingSerializer,
    AccessAttemptSerializer,
    CameraSerializer
)

logger = logging.getLogger(__name__)


class AuthorizedPersonViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour gérer les personnes autorisées à accéder à la zone privée.
    
    Permet de CRUD complet sur les personnes autorisées.
    """
    queryset = AuthorizedPerson.objects.all()
    serializer_class = AuthorizedPersonSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['is_active', 'department']
    search_fields = ['name', 'employee_id', 'department']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']


class FaceEncodingViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour gérer les encodages faciaux.
    """
    queryset = FaceEncoding.objects.all()
    serializer_class = FaceEncodingSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['person', 'encoding_type']
    ordering_fields = ['created_at']
    ordering = ['-created_at']


class AccessAttemptViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet en lecture seule pour consulter les tentatives d'accès.
    """
    queryset = AccessAttempt.objects.all()
    serializer_class = AccessAttemptSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['camera', 'access_result', 'incident_type', 'person']
    ordering_fields = ['timestamp', 'recognition_score']
    ordering = ['-timestamp']


@swagger_auto_schema(
    method='get',
    operation_description='Statistiques des tentatives d\'accès à la zone privée',
    tags=['Zone Privée']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def private_zone_stats(request):
    """
    Retourne les statistiques des tentatives d'accès à la zone privée.
    
    GET /api/private-zone/stats/?days=7&camera_id=1
    """
    try:
        days = int(request.query_params.get('days', 7))
        camera_id = request.query_params.get('camera_id')
        
        since = timezone.now() - timedelta(days=days)
        
        queryset = AccessAttempt.objects.filter(timestamp__gte=since)
        if camera_id:
            queryset = queryset.filter(camera_id=camera_id)
        
        # Statistiques globales
        total_attempts = queryset.count()
        authorized = queryset.filter(access_result='authorized').count()
        unauthorized = queryset.filter(access_result='unauthorized').count()
        no_face = queryset.filter(access_result='no_face').count()
        errors = queryset.filter(access_result='error').count()
        
        # Statistiques par personne
        person_stats = queryset.filter(person__isnull=False).values(
            'person__name', 'person__employee_id'
        ).annotate(
            total=Count('id'),
            authorized_count=Count('id', filter=Q(access_result='authorized')),
            unauthorized_count=Count('id', filter=Q(access_result='unauthorized'))
        ).order_by('-total')
        
        # Statistiques par heure
        hourly_stats = queryset.extra(
            select={'hour': 'hour'}
        ).values('hour').annotate(
            count=Count('id'),
            authorized=Count('id', filter=Q(access_result='authorized'))
        ).order_by('hour')
        
        # Statistiques par type d'incident
        incident_stats = queryset.exclude(incident_type='none').values(
            'incident_type'
        ).annotate(
            count=Count('id')
        ).order_by('-count')
        
        return Response({
            'period_days': days,
            'total_attempts': total_attempts,
            'by_result': {
                'authorized': authorized,
                'unauthorized': unauthorized,
                'no_face': no_face,
                'error': errors
            },
            'authorization_rate': round((authorized / total_attempts * 100) if total_attempts > 0 else 0, 2),
            'by_person': list(person_stats),
            'by_hour': list(hourly_stats),
            'by_incident_type': list(incident_stats),
            'timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur private_zone_stats: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description='Liste des personnes autorisées avec leurs encodages',
    tags=['Zone Privée']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def authorized_persons_list(request):
    """
    Liste toutes les personnes autorisées avec leurs encodages.
    
    GET /api/private-zone/persons/
    """
    try:
        persons = AuthorizedPerson.objects.filter(is_active=True).prefetch_related('face_encodings')
        
        result = []
        for person in persons:
            encodings_count = person.face_encodings.count()
            result.append({
                'id': person.id,
                'name': person.name,
                'employee_id': person.employee_id,
                'department': person.department,
                'is_active': person.is_active,
                'encodings_count': encodings_count,
                'has_encodings': encodings_count > 0,
                'created_at': person.created_at.isoformat() if person.created_at else None
            })
        
        return Response({
            'persons': result,
            'total': len(result),
            'with_encodings': sum(1 for p in result if p['has_encodings'])
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur authorized_persons_list: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@swagger_auto_schema(
    method='get',
    operation_description='Historique des tentatives d\'accès récentes',
    tags=['Zone Privée']
)
@api_view(['GET'])
@permission_classes([AllowAny])
def access_attempts_recent(request):
    """
    Retourne les tentatives d'accès récentes.
    
    GET /api/private-zone/access-attempts/?limit=50&camera_id=1
    """
    try:
        limit = int(request.query_params.get('limit', 50))
        camera_id = request.query_params.get('camera_id')
        
        queryset = AccessAttempt.objects.select_related('camera', 'person', 'incident').all()
        if camera_id:
            queryset = queryset.filter(camera_id=camera_id)
        
        attempts = queryset.order_by('-timestamp')[:limit]
        
        result = []
        for attempt in attempts:
            result.append({
                'id': attempt.id,
                'camera': {
                    'id': attempt.camera.id,
                    'name': attempt.camera.name,
                    'location': attempt.camera.location
                },
                'person': {
                    'id': attempt.person.id,
                    'name': attempt.person.name,
                    'employee_id': attempt.person.employee_id
                } if attempt.person else None,
                'access_result': attempt.access_result,
                'recognition_score': attempt.recognition_score,
                'face_detected': attempt.face_detected,
                'incident_type': attempt.incident_type,
                'incident_id': attempt.incident.id if attempt.incident else None,
                'timestamp': attempt.timestamp.isoformat(),
                'hour': attempt.hour,
                'zone_type': attempt.zone_type
            })
        
        return Response({
            'attempts': result,
            'count': len(result)
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.exception(f"Erreur access_attempts_recent: {e}")
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )



