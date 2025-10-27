from django.contrib import admin
from .models import Camera, Incident, Alert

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