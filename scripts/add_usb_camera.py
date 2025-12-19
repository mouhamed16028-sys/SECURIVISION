#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script pour ajouter une nouvelle caméra USB à la base de données Django.
Usage: python scripts/add_usb_camera.py
"""

import os
import sys
import django

# Configuration du chemin Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import Camera

def add_usb_camera():
    """
    Ajoute une nouvelle caméra USB à la base de données.
    """
    print("=" * 60)
    print("AJOUT D'UNE NOUVELLE CAMERA USB")
    print("=" * 60)
    print()
    
    # Demander les informations à l'utilisateur
    print("Entrez les informations de la nouvelle caméra USB:")
    print()
    
    name = input("Nom de la caméra (ex: 'Caméra USB 2', 'Webcam Externe'): ").strip()
    if not name:
        name = "Caméra USB 2"
        print(f"Nom par défaut utilisé: {name}")
    
    location = input("Emplacement/Localisation (ex: 'Bureau', 'Salle de réunion'): ").strip()
    if not location:
        location = "Bureau"
        print(f"Emplacement par défaut utilisé: {location}")
    
    # Vérifier si une caméra avec ce nom existe déjà
    existing = Camera.objects.filter(name=name).first()
    if existing:
        print()
        print(f"[ATTENTION] Une caméra avec le nom '{name}' existe déjà!")
        response = input("Voulez-vous la remplacer? (o/n): ").strip().lower()
        if response != 'o':
            print("Opération annulée.")
            return
        existing.delete()
        print(f"Ancienne caméra '{name}' supprimée.")
    
    # Créer la nouvelle caméra
    camera = Camera.objects.create(
        name=name,
        ip_address='127.0.0.1',  # IP locale pour les caméras USB
        location=location,
        status='active'
    )
    
    print()
    print("=" * 60)
    print("[OK] CAMERA AJOUTEE AVEC SUCCES!")
    print("=" * 60)
    print(f"ID: {camera.id}")
    print(f"Nom: {camera.name}")
    print(f"Emplacement: {camera.location}")
    print(f"IP: {camera.ip_address}")
    print(f"Statut: {camera.status}")
    print()
    print("La caméra apparaîtra maintenant dans le dashboard.")
    print("Rafraîchissez la page pour la voir.")
    print()

if __name__ == '__main__':
    try:
        add_usb_camera()
    except KeyboardInterrupt:
        print("\n\nOpération annulée par l'utilisateur.")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERREUR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

























