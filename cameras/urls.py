"""
URLs pour l'app cameras
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AuthorizedPersonViewSet,
    FaceEncodingViewSet,
    AccessAttemptViewSet,
    private_zone_stats,
    authorized_persons_list,
    access_attempts_recent
)

router = DefaultRouter()
router.register(r'authorized-persons', AuthorizedPersonViewSet, basename='authorized-person')
router.register(r'face-encodings', FaceEncodingViewSet, basename='face-encoding')
router.register(r'access-attempts', AccessAttemptViewSet, basename='access-attempt')

urlpatterns = [
    path('stats/', private_zone_stats, name='private-zone-stats'),
    path('persons/', authorized_persons_list, name='authorized-persons-list'),
    path('access-attempts/recent/', access_attempts_recent, name='access-attempts-recent'),  # Renommé pour éviter conflit
    path('', include(router.urls)),
]

