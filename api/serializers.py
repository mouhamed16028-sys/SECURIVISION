from rest_framework import serializers
from .models import Camera, Incident, Alert, AIDetection, IncidentPhoto, HybridAnalysis, ChatConversation, IncidentCapture

class CameraSerializer(serializers.ModelSerializer):
    class Meta:
        model = Camera
        fields = '__all__'

class IncidentSerializer(serializers.ModelSerializer):
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    camera_location = serializers.CharField(source='camera.location', read_only=True)
    
    class Meta:
        model = Incident
        fields = '__all__'

class AlertSerializer(serializers.ModelSerializer):
    incident_camera = serializers.CharField(source='incident.camera.name', read_only=True)
    
    class Meta:
        model = Alert
        fields = '__all__'

class AIDetectionSerializer(serializers.ModelSerializer):
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    detection_type_display = serializers.CharField(source='get_detection_type_display', read_only=True)
    
    class Meta:
        model = AIDetection
        fields = '__all__'


class IncidentPhotoSerializer(serializers.ModelSerializer):
    incident_camera = serializers.CharField(source='incident.camera.name', read_only=True)
    
    class Meta:
        model = IncidentPhoto
        fields = '__all__'


class HybridAnalysisSerializer(serializers.ModelSerializer):
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = HybridAnalysis
        fields = '__all__'


class ChatConversationSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True)
    
    class Meta:
        model = ChatConversation
        fields = '__all__'


class IncidentCaptureSerializer(serializers.ModelSerializer):
    """
    Serializer pour les captures d'incidents
    """
    incident_type = serializers.CharField(source='incident.incident_type', read_only=True)
    camera_name = serializers.CharField(source='incident.camera.name', read_only=True)
    image_url = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    
    class Meta:
        model = IncidentCapture
        fields = [
            'id', 'incident', 'sequence_number', 'timestamp',
            'has_detections', 'detection_count', 'detection_overlay',
            'incident_type', 'camera_name', 'image_url', 'thumbnail_url'
        ]
        read_only_fields = ['timestamp']
    
    def get_image_url(self, obj):
        """Retourne l'URL de l'image complète"""
        return f"/api/captures/{obj.id}/image/"
    
    def get_thumbnail_url(self, obj):
        """Retourne l'URL de la miniature"""
        return f"/api/captures/{obj.id}/thumbnail/"
