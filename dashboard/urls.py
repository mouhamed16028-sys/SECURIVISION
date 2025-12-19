from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard-home'),
    path('cameras/', views.cameras, name='dashboard-cameras'),
    path('incidents/', views.incidents, name='dashboard-incidents'),
    path('analytics/', views.analytics, name='dashboard-analytics'),
    path('parametres/', views.parametres, name='dashboard-parametres'),
    # Chatbot supprimé - maintenant intégré dans base.html via /api/chatbot/chat/
]