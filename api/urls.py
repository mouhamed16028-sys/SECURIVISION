from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CameraViewSet, IncidentViewSet, AlertViewSet, receive_ia_detection, sync_milestone_cameras

router = DefaultRouter()
router.register(r'cameras', CameraViewSet)
router.register(r'incidents', IncidentViewSet)
router.register(r'alerts', AlertViewSet)

urlpatterns = [
    path('ia/detections/', receive_ia_detection, name='ia-detections'),
    path('milestone/cameras/sync/', sync_milestone_cameras, name='milestone-sync'),
    path('', include(router.urls)),
]
