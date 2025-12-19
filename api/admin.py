from django.contrib import admin
from .models import Camera, Incident, Alert, AIDetection, IncidentPhoto, HybridAnalysis, ChatConversation, IncidentCapture, SystemSettings

@admin.register(Camera)
class CameraAdmin(admin.ModelAdmin):
    list_display = ['name', 'ip_address', 'location', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['name', 'location', 'ip_address']
    list_editable = ['status']

@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ['camera', 'incident_type', 'timestamp', 'is_resolved']
    list_filter = ['incident_type', 'is_resolved', 'timestamp']
    search_fields = ['camera__name', 'description']
    date_hierarchy = 'timestamp'

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ['incident', 'alert_level', 'created_at', 'is_acknowledged']
    list_filter = ['alert_level', 'is_acknowledged', 'created_at']
    search_fields = ['incident__camera__name', 'message']
    list_editable = ['is_acknowledged']

@admin.register(AIDetection)
class AIDetectionAdmin(admin.ModelAdmin):
    list_display = ['camera', 'detection_type', 'confidence', 'timestamp']
    list_filter = ['detection_type', 'timestamp', 'camera']
    search_fields = ['camera__name', 'detection_type']
    date_hierarchy = 'timestamp'
    readonly_fields = ['timestamp']

@admin.register(IncidentPhoto)
class IncidentPhotoAdmin(admin.ModelAdmin):
    list_display = ['incident', 'photo_index', 'timestamp']
    list_filter = ['incident__camera', 'timestamp']
    search_fields = ['incident__camera__name']
    readonly_fields = ['timestamp', 'photo_data']

@admin.register(HybridAnalysis)
class HybridAnalysisAdmin(admin.ModelAdmin):
    list_display = ['camera', 'risk_level', 'is_real_incident', 'timestamp']
    list_filter = ['is_real_incident', 'risk_level', 'timestamp', 'camera']
    search_fields = ['camera__name']
    date_hierarchy = 'timestamp'
    readonly_fields = ['timestamp', 'processing_time']

@admin.register(ChatConversation)
class ChatConversationAdmin(admin.ModelAdmin):
    list_display = ['user', 'intent', 'timestamp']
    list_filter = ['intent', 'timestamp']
    search_fields = ['user__username', 'user_message', 'bot_response']
    date_hierarchy = 'timestamp'
    readonly_fields = ['timestamp']

@admin.register(IncidentCapture)
class IncidentCaptureAdmin(admin.ModelAdmin):
    list_display = ['incident', 'sequence_number', 'has_detections', 'detection_count', 'timestamp']
    list_filter = ['has_detections', 'timestamp', 'incident__incident_type']
    search_fields = ['incident__camera__name', 'incident__description']
    date_hierarchy = 'timestamp'
    readonly_fields = ['timestamp', 'image_data', 'detection_overlay']
    ordering = ['incident', 'sequence_number']

@admin.register(SystemSettings)
class SystemSettingsAdmin(admin.ModelAdmin):
    list_display = ('id', 'email_notifications_enabled', 'email_from', 'email_recipients')
    list_editable = ('email_notifications_enabled', 'email_from', 'email_recipients')
    fields = ('email_notifications_enabled', 'email_from', 'email_recipients')
    
    def has_add_permission(self, request):
        # Empêcher l'ajout multiple
        return not SystemSettings.objects.exists()
    
    def has_delete_permission(self, request, obj=None):
        # Empêcher la suppression (singleton)
        return False
