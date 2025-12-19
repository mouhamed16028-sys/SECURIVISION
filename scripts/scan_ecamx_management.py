"""
Management command Django pour scanner et intégrer la caméra EcamX.

Usage:
    python manage.py scan_ecamx [--network 10.25.16] [--location "Zone Principale"] [--auto]
"""

from django.core.management.base import BaseCommand
from django.conf import settings
import sys
import os

# Importer les fonctions du script de scan
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scan_ecamx_camera import (
    scan_network,
    integrate_camera_to_django,
    NETWORK_BASE,
    CAMERA_PORTS
)


class Command(BaseCommand):
    help = 'Scanne le réseau pour détecter et intégrer automatiquement la caméra EcamX'

    def add_arguments(self, parser):
        parser.add_argument(
            '--network',
            type=str,
            default=NETWORK_BASE,
            help=f'Base du réseau à scanner (défaut: {NETWORK_BASE})'
        )
        parser.add_argument(
            '--location',
            type=str,
            default='Zone Principale',
            help='Localisation de la caméra (défaut: "Zone Principale")'
        )
        parser.add_argument(
            '--auto',
            action='store_true',
            help='Intégration automatique sans confirmation'
        )
        parser.add_argument(
            '--ip',
            type=str,
            help='Scanner une IP spécifique (ex: 10.25.16.31)'
        )

    def handle(self, *args, **options):
        network_base = options['network']
        location = options['location']
        auto = options['auto']
        specific_ip = options.get('ip')

        self.stdout.write(self.style.SUCCESS('\n' + '='*70))
        self.stdout.write(self.style.SUCCESS('SCAN ECAMX - DÉTECTION ET INTÉGRATION CAMÉRA'))
        self.stdout.write(self.style.SUCCESS('='*70))
        
        if specific_ip:
            # Scanner une IP spécifique
            from scan_ecamx_camera import scan_ip_for_camera
            self.stdout.write(f'\n[SCAN] IP spécifique: {specific_ip}')
            camera_info = scan_ip_for_camera(specific_ip)
            
            if camera_info and camera_info.get('is_camera'):
                self.stdout.write(self.style.SUCCESS(f'\n✓ Caméra détectée sur {specific_ip}!'))
                camera = integrate_camera_to_django(camera_info, location, auto_confirm=auto)
                if camera:
                    self.stdout.write(self.style.SUCCESS(f'\n✅ Caméra {camera.name} intégrée avec succès!'))
            else:
                self.stdout.write(self.style.ERROR(f'\n❌ Aucune caméra détectée sur {specific_ip}'))
        else:
            # Scanner tout le réseau
            cameras_found = scan_network(network_base=network_base)
            
            if not cameras_found:
                self.stdout.write(self.style.ERROR('\n❌ Aucune caméra détectée sur le réseau.'))
                return
            
            # Intégrer les caméras
            for cam_info in cameras_found:
                cam_type = cam_info.get('camera_type_info', {})
                if cam_type.get('manufacturer') == 'EcamX' or cam_type.get('confidence', 0) >= 70:
                    camera = integrate_camera_to_django(cam_info, location, auto_confirm=auto)
                    if camera:
                        self.stdout.write(self.style.SUCCESS(f'\n✅ Caméra {camera.name} intégrée avec succès!'))

























