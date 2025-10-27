from rest_framework import viewsets, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Camera, Incident, Alert
from .serializers import CameraSerializer, IncidentSerializer, AlertSerializer

class CameraViewSet(viewsets.ModelViewSet):
    queryset = Camera.objects.all()
    serializer_class = CameraSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status']
    search_fields = ['name', 'location', 'ip_address']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']

class IncidentViewSet(viewsets.ModelViewSet):
    queryset = Incident.objects.all()
    serializer_class = IncidentSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['incident_type', 'is_resolved', 'camera']
    search_fields = ['camera__name', 'description']
    ordering_fields = ['timestamp', 'camera__name']
    ordering = ['-timestamp']

class AlertViewSet(viewsets.ModelViewSet):
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['alert_level', 'is_acknowledged', 'incident']
    search_fields = ['incident__camera__name', 'message']
    ordering_fields = ['created_at', 'alert_level']
    ordering = ['-created_at']
