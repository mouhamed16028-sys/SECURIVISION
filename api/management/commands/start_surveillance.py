"""
Commande Django pour démarrer/arrêter la surveillance automatique
Usage: python manage.py start_surveillance [--stop] [--camera 0]
"""
from django.core.management.base import BaseCommand
from api.surveillance_service import surveillance_service
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Démarre ou arrête la surveillance automatique'

    def add_arguments(self, parser):
        parser.add_argument(
            '--stop',
            action='store_true',
            help='Arrêter la surveillance',
        )
        parser.add_argument(
            '--camera',
            type=int,
            default=0,
            help='Index de la caméra USB (défaut: 0)',
        )
        parser.add_argument(
            '--status',
            action='store_true',
            help='Afficher le statut de la surveillance',
        )

    def handle(self, *args, **options):
        if options['status']:
            stats = surveillance_service.get_stats()
            if stats['running']:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✅ Surveillance ACTIVE\n"
                        f"   Caméra: USB {stats['camera_index']}\n"
                        f"   Détections: {stats['detection_count']}\n"
                        f"   Incidents: {stats['incident_count']}"
                    )
                )
            else:
                self.stdout.write(
                    self.style.WARNING("⚠️ Surveillance INACTIVE")
                )
            return
        
        if options['stop']:
            if surveillance_service.is_running():
                surveillance_service.stop()
                self.stdout.write(
                    self.style.SUCCESS('✅ Surveillance arrêtée')
                )
            else:
                self.stdout.write(
                    self.style.WARNING('⚠️ Surveillance déjà arrêtée')
                )
            return
        
        # Démarrer la surveillance
        if surveillance_service.is_running():
            self.stdout.write(
                self.style.WARNING('⚠️ Surveillance déjà en cours')
            )
            return
        
        camera_index = options['camera']
        if surveillance_service.start(camera_index=camera_index):
            self.stdout.write(
                self.style.SUCCESS(
                    f'✅ Surveillance démarrée (caméra USB {camera_index})\n'
                    f'   La surveillance tourne maintenant en arrière-plan.\n'
                    f'   Utilisez "python manage.py start_surveillance --stop" pour arrêter.'
                )
            )
        else:
            self.stdout.write(
                self.style.ERROR('❌ Échec du démarrage de la surveillance')
            )






