from rest_framework import serializers
from .models import Camera, Incident, Alert

class CameraSerializer(serializers.ModelSerializer):
    class Meta:
        model = Camera
        fields = '__all__'

class IncidentSerializer(serializers.ModelSerializer):
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    
    class Meta:
        model = Incident
        fields = '__all__'

class AlertSerializer(serializers.ModelSerializer):
    incident_camera = serializers.CharField(source='incident.camera.name', read_only=True)
    
    class Meta:
        model = Alert
        fields = '__all__'
