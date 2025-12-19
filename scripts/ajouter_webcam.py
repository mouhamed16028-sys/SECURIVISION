#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script simple pour ajouter rapidement votre webcam au système SecuriVision.
Usage: python scripts/ajouter_webcam.py
"""

import os
import sys
import django

# Configuration du chemin Django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import Camera

def ajouter_webcam():
    """
    Ajoute votre webcam au système SecuriVision.
    """
    print("=" * 60)
    print("🎥 AJOUT DE VOTRE WEBCAM À SECURIVISION")
    print("=" * 60)
    print()
    
    # Vérifier si une webcam existe déjà
    webcam_existante = Camera.objects.filter(
        ip_address='127.0.0.1'
    ).first()
    
    if webcam_existante:
        print(f"⚠️  Une webcam existe déjà: '{webcam_existante.name}'")
        print(f"   Emplacement: {webcam_existante.location}")
        print(f"   Statut: {webcam_existante.status}")
        print()
        reponse = input("Voulez-vous la remplacer? (o/n): ").strip().lower()
        if reponse != 'o':
            print("Opération annulée.")
            return
        webcam_existante.delete()
        print("✅ Ancienne webcam supprimée.")
        print()
    
    # Informations par défaut
    print("Entrez les informations de votre webcam (appuyez sur Entrée pour les valeurs par défaut):")
    print()
    
    nom = input("Nom de la webcam [Webcam PC]: ").strip()
    if not nom:
        nom = "Webcam PC"
    
    emplacement = input("Emplacement [Bureau]: ").strip()
    if not emplacement:
        emplacement = "Bureau"
    
    # Créer la caméra
    webcam = Camera.objects.create(
        name=nom,
        ip_address='127.0.0.1',  # IP locale pour les webcams USB
        location=emplacement,
        status='active'
    )
    
    print()
    print("=" * 60)
    print("✅ WEBCAM AJOUTÉE AVEC SUCCÈS!")
    print("=" * 60)
    print(f"📷 Nom: {webcam.name}")
    print(f"📍 Emplacement: {webcam.location}")
    print(f"🌐 IP: {webcam.ip_address}")
    print(f"✅ Statut: {webcam.status}")
    print(f"🆔 ID: {webcam.id}")
    print()
    print("🎉 Votre webcam est maintenant disponible dans le dashboard!")
    print("   Accédez à: http://127.0.0.1:8000/dashboard/cameras/")
    print()
    print("💡 Pour démarrer le streaming:")
    print("   1. Allez sur la page des caméras")
    print("   2. Cliquez sur '▶️ Démarrer la caméra' pour votre webcam")
    print("   3. Autorisez l'accès à la caméra dans votre navigateur")
    print()

if __name__ == '__main__':
    try:
        ajouter_webcam()
    except KeyboardInterrupt:
        print("\n\n❌ Opération annulée.")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ ERREUR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)






















