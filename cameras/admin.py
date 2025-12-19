from django.contrib import admin
from django.utils.html import format_html
import json
from .models import Camera, AuthorizedPerson, FaceEncoding


@admin.register(Camera)
class CameraAdmin(admin.ModelAdmin):
    list_display = ('name', 'location', 'ip_address', 'is_active', 'get_zone_display')
    list_filter = ('location', 'is_active')
    search_fields = ('name', 'location', 'ip_address')
    
    def get_zone_display(self, obj):
        """Affiche la zone avec une couleur"""
        zone = obj.get_zone_type()
        colors = {
            'principale': 'blue',
            'privée': 'red',
            'inconnue': 'gray'
        }
        color = colors.get(zone, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            zone.upper()
        )
    get_zone_display.short_description = 'Zone'


class FaceEncodingInline(admin.TabularInline):
    model = FaceEncoding
    extra = 1
    fields = ('encoding_type', 'created_at', 'encoding_preview')
    readonly_fields = ('encoding_preview', 'created_at')
    
    def encoding_preview(self, obj):
        if obj.encoding:
            try:
                data = json.loads(obj.encoding)
                norm = sum(x*x for x in data) ** 0.5
                return f"Vecteur {len(data)}D (norme: {norm:.2f})"
            except:
                return "Encodage invalide"
        return "Aucun"
    encoding_preview.short_description = "Aperçu encodage"


@admin.register(AuthorizedPerson)
class AuthorizedPersonAdmin(admin.ModelAdmin):
    list_display = ('name', 'employee_id', 'department', 'is_active', 'face_encodings_count')
    list_filter = ('department', 'is_active', 'created_at')
    search_fields = ('name', 'employee_id', 'department')
    inlines = [FaceEncodingInline]
    
    def face_encodings_count(self, obj):
        count = obj.face_encodings.count()
        color = 'green' if count > 0 else 'red'
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            count
        )
    face_encodings_count.short_description = "Encodages"


@admin.register(FaceEncoding)
class FaceEncodingAdmin(admin.ModelAdmin):
    list_display = ('person', 'encoding_type', 'created_at', 'encoding_preview')
    list_filter = ('encoding_type', 'created_at')
    search_fields = ('person__name', 'person__employee_id')
    readonly_fields = ('encoding_preview',)
    
    def encoding_preview(self, obj):
        if obj.encoding:
            try:
                data = json.loads(obj.encoding)
                norm = sum(x*x for x in data) ** 0.5
                return f"Vecteur {len(data)}D (norme: {norm:.2f})"
            except:
                return "Encodage invalide"
        return "Aucun"
    encoding_preview.short_description = "Aperçu encodage"

