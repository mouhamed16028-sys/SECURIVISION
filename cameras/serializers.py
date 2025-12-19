"""
Serializers pour les modèles de caméras et personnes autorisées
"""
from rest_framework import serializers
from .models import Camera, AuthorizedPerson, FaceEncoding, AccessAttempt


class CameraSerializer(serializers.ModelSerializer):
    zone_type = serializers.CharField(source='get_zone_type', read_only=True)
    is_private_zone = serializers.BooleanField(source='is_private_zone', read_only=True)
    is_main_zone = serializers.BooleanField(source='is_main_zone', read_only=True)
    
    class Meta:
        model = Camera
        fields = ['id', 'name', 'location', 'ip_address', 'usb_port', 'is_active', 
                  'zone_type', 'is_private_zone', 'is_main_zone']


class AuthorizedPersonSerializer(serializers.ModelSerializer):
    encodings_count = serializers.IntegerField(source='face_encodings.count', read_only=True)
    
    class Meta:
        model = AuthorizedPerson
        fields = ['id', 'name', 'employee_id', 'department', 'is_active', 
                  'created_at', 'updated_at', 'encodings_count']


class FaceEncodingSerializer(serializers.ModelSerializer):
    person_name = serializers.CharField(source='person.name', read_only=True)
    
    class Meta:
        model = FaceEncoding
        fields = ['id', 'person', 'person_name', 'encoding', 'encoding_type', 'created_at']
        read_only_fields = ['created_at']


class AccessAttemptSerializer(serializers.ModelSerializer):
    camera_name = serializers.CharField(source='camera.name', read_only=True)
    person_name = serializers.CharField(source='person.name', read_only=True, allow_null=True)
    
    class Meta:
        model = AccessAttempt
        fields = ['id', 'camera', 'camera_name', 'person', 'person_name', 
                  'access_result', 'recognition_score', 'face_detected',
                  'incident_type', 'incident', 'timestamp', 'hour', 'zone_type', 'metadata']
        read_only_fields = ['timestamp']



