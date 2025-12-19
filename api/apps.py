from django.apps import AppConfig
import logging
import threading

logger = logging.getLogger(__name__)

class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'
    verbose_name = 'API Securivision'
    
    def ready(self):
        """Démarre la surveillance automatique si activée"""
        from django.conf import settings
        
        # Vérifier si la surveillance automatique est activée
        if getattr(settings, 'AUTOMATIC_SURVEILLANCE_ENABLED', False):
            # Démarrer dans un thread séparé pour ne pas bloquer le démarrage de Django
            def start_surveillance():
                try:
                    import time
                    # Attendre un peu que Django soit complètement initialisé
                    time.sleep(2)
                    
                    from api.surveillance_service import surveillance_service
                    camera_index = getattr(settings, 'AUTOMATIC_SURVEILLANCE_CAMERA_INDEX', 0)
                    
                    if surveillance_service.start(camera_index=camera_index):
                        logger.info(f"✅ Surveillance automatique démarrée (caméra USB {camera_index})")
                    else:
                        logger.warning("⚠️ Échec du démarrage de la surveillance automatique")
                except Exception as e:
                    logger.error(f"Erreur lors du démarrage de la surveillance: {e}", exc_info=True)
            
            # Démarrer dans un thread daemon
            thread = threading.Thread(target=start_surveillance, daemon=True)
            thread.start()
            logger.info("Thread de surveillance automatique lancé")