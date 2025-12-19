from django.shortcuts import render
from django.http import JsonResponse
from datetime import datetime, timedelta
from django.db.models import Count, Q
from api.models import Camera, Incident, Alert
from .ai_simulator import SECURIVISIONAISimulator
import json

def dashboard_home(request):
    """
    Vue principale du tableau de bord avec statistiques réelles depuis la base de données.
    """
    try:
        # Statistiques caméras
        total_cameras = Camera.objects.count()
        active_cameras = Camera.objects.filter(status='active').count()
        
        # Statistiques incidents aujourd'hui
        from django.utils import timezone
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        incidents_today = Incident.objects.filter(timestamp__gte=today_start).count()
        
        # Alertes non résolues
        active_alerts = Alert.objects.filter(is_acknowledged=False).count()
        
        # Statistiques pour les cartes
        stats = {
            'cameras': total_cameras or 0,
            'incidents': incidents_today,
            'alerts': active_alerts,
            'online': active_cameras
        }
        
        # Récupérer la caméra EasyCamera USB pour l'affichage principal
        main_camera = Camera.objects.filter(
            Q(name__icontains='USB') | Q(ip_address='127.0.0.1'),
            status='active'
        ).first()
        
        # Si pas de caméra USB, prendre la première caméra active
        if not main_camera:
            main_camera = Camera.objects.filter(status='active').first()
        
        # Déterminer si c'est une caméra USB
        is_usb_camera = False
        if main_camera:
            is_usb_camera = 'USB' in main_camera.name or main_camera.ip_address == '127.0.0.1'
        
    except Exception as e:
        # En cas d'erreur, utiliser des valeurs par défaut
        stats = {
            'cameras': 0,
            'incidents': 0,
            'alerts': 0,
            'online': 0
        }
        main_camera = None
        is_usb_camera = False
    
    context = {
        'page_title': 'Tableau de Bord',
        'stats': stats,
        'main_camera': main_camera,
        'is_usb_camera': is_usb_camera
    }
    return render(request, 'dashboard/home.html', context)

def cameras(request):
    """
    Vue pour afficher toutes les caméras depuis la base de données.
    """
    try:
        # Récupérer toutes les caméras avec leur statut
        cameras_list = Camera.objects.all().order_by('name')
        
        # Calculer les stats
        total_cameras = Camera.objects.count()
        online_cameras = Camera.objects.filter(status='active').count()
        offline_cameras = Camera.objects.filter(status__in=['inactive', 'maintenance']).count()
        availability_rate = (online_cameras / total_cameras * 100) if total_cameras > 0 else 0
        
        # Ajouter is_usb_camera pour chaque caméra
        cameras_with_usb_flag = []
        for camera in cameras_list:
            is_usb = 'USB' in camera.name or camera.ip_address == '127.0.0.1'
            cameras_with_usb_flag.append({
                'camera': camera,
                'is_usb': is_usb
            })
        
        context = {
            'page_title': 'Caméras',
            'cameras_data': cameras_with_usb_flag,
            'cameras': cameras_list,  # Garder pour compatibilité
            'stats': {
                'total': total_cameras,
                'online': online_cameras,
                'offline': offline_cameras,
                'availability': round(availability_rate, 1)
            }
        }
    except Exception as e:
        context = {
            'page_title': 'Caméras',
            'cameras_data': [],
            'cameras': [],
            'stats': {
                'total': 0,
                'online': 0,
                'offline': 0,
                'availability': 0
            }
        }
    
    return render(request, 'dashboard/cameras.html', context)

def incidents(request):
    """
    Vue pour afficher tous les incidents depuis la base de données.
    OPTIMISÉ : Limite à 100 incidents récents + requêtes optimisées
    """
    try:
        from django.utils import timezone
        from django.db.models import Count, Q
        from datetime import timedelta
        import logging
        
        logger = logging.getLogger(__name__)
        
        # OPTIMISATION : Limiter à 100 incidents les plus récents pour la fluidité
        # Utiliser select_related pour éviter les requêtes N+1
        incidents_list = Incident.objects.select_related('camera').filter(
            timestamp__gte=timezone.now() - timedelta(days=30)
        ).order_by('-timestamp')[:100]  # LIMITE : 100 incidents max
        
        # DEBUG : Logger le nombre d'incidents trouvés
        logger.info(f"📊 Incidents trouvés pour dashboard: {incidents_list.count()}")
        
        # Convertir en liste pour forcer l'évaluation de la requête
        incidents_list = list(incidents_list)
        logger.info(f"📊 Incidents convertis en liste: {len(incidents_list)}")
        
        # OPTIMISATION : Calculer toutes les stats en une seule requête avec aggregation
        today_start = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Une seule requête pour toutes les stats
        stats_query = Incident.objects.aggregate(
            total=Count('id'),
            today=Count('id', filter=Q(timestamp__gte=today_start)),
            resolved=Count('id', filter=Q(is_resolved=True)),
            pending=Count('id', filter=Q(is_resolved=False)),
            motion=Count('id', filter=Q(incident_type='motion')),
            intrusion=Count('id', filter=Q(incident_type='intrusion')),
            object=Count('id', filter=Q(incident_type='object')),
            fire=Count('id', filter=Q(incident_type='fire'))
        )
        
        context = {
            'page_title': 'Incidents',
            'incidents': incidents_list,
            'stats': {
                'total': stats_query.get('total', 0),
                'today': stats_query.get('today', 0),
                'resolved': stats_query.get('resolved', 0),
                'pending': stats_query.get('pending', 0),
                'by_type': {
                    'motion': stats_query.get('motion', 0),
                    'intrusion': stats_query.get('intrusion', 0),
                    'object': stats_query.get('object', 0),
                    'fire': stats_query.get('fire', 0)
                }
            }
        }
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Erreur dans incidents view: {e}")
        context = {
            'page_title': 'Incidents',
            'incidents': [],
            'stats': {
                'total': 0,
                'today': 0,
                'resolved': 0,
                'pending': 0,
                'by_type': {
                    'motion': 0,
                    'intrusion': 0,
                    'object': 0,
                    'fire': 0
                }
            }
        }
    
    return render(request, 'dashboard/incidents.html', context)

def analytics(request):
    """
    Vue pour les analytics avec données réelles.
    """
    try:
        # Calculer les métriques pour les KPI
        from datetime import date
        
        # Mouvements détectés (30 derniers jours)
        from django.utils import timezone
        thirty_days_ago = timezone.now() - timedelta(days=30)
        movements_count = Incident.objects.filter(
            incident_type='motion',
            timestamp__gte=thirty_days_ago
        ).count()
        
        # Taux de détection (ratio caméras actives / total)
        total_cameras = Camera.objects.count()
        active_cameras = Camera.objects.filter(status='active').count()
        detection_rate = (active_cameras / total_cameras * 100) if total_cameras > 0 else 0
        
        # Activité dernières 24h (incidents récents)
        last_24h = timezone.now() - timedelta(hours=24)
        activity_24h = Incident.objects.filter(timestamp__gte=last_24h).count()
        
        context = {
            'page_title': 'Analytics',
            'stats': {
                'movements': movements_count,
                'detection_rate': round(detection_rate, 1),
                'activity_24h': activity_24h,
                'cameras_count': active_cameras
            }
        }
    except Exception as e:
        context = {
            'page_title': 'Analytics',
            'stats': {
                'movements': 0,
                'detection_rate': 0,
                'activity_24h': 0,
                'cameras_count': 0
            }
        }
    
    return render(request, 'dashboard/analytics.html', context)

def parametres(request):
    """
    Vue pour les paramètres système.
    """
    try:
        # Données pour les paramètres
        cameras_list = Camera.objects.all().order_by('name')
        
        context = {
            'page_title': 'Paramètres',
            'cameras': cameras_list
        }
    except Exception as e:
        context = {
            'page_title': 'Paramètres',
            'cameras': []
        }
    
    return render(request, 'dashboard/parametres.html', context)

from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def ai_chat_endpoint(request):
    """
    Endpoint pour le chatbot IA simulé.
    Désactivé CSRF pour permettre les requêtes depuis le frontend.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            user_message = data.get('message', '').strip()
            
            if not user_message:
                return JsonResponse({'error': 'Message vide'}, status=400)
            
            # Utiliser le simulateur IA
            ai_simulator = SECURIVISIONAISimulator()
            ai_response = ai_simulator.process_message(user_message)
            
            from django.utils import timezone
            return JsonResponse({
                'response': ai_response,
                'timestamp': timezone.now().isoformat(),
                'message_id': f"msg_{timezone.now().strftime('%Y%m%d_%H%M%S')}"
            })
            
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON invalide'}, status=400)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    
    return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

def chatbot_view(request):
    """
    Vue pour l'interface chatbot intelligent.
    """
    context = {
        'page_title': 'Chatbot Intelligent'
    }
    return render(request, 'dashboard/chatbot.html', context)
