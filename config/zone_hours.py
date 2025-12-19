"""
CONFIGURATION DES PLAGES HORAIRES
==================================

Modifiez simplement les valeurs ci-dessous pour changer les plages horaires.

IMPORTANT: Après modification, redémarrez le serveur Django pour que les changements soient pris en compte.
"""

# ============================================================================
# ZONE PRINCIPALE - Heures critiques
# ============================================================================
# Pendant ces heures, les incidents sont créés si une personne est détectée
# Format: heure de début, heure de fin (0-23)
ZONE_PRINCIPALE_HEURE_DEBUT = 10 # Exemple: 20h (20:00)
ZONE_PRINCIPALE_HEURE_FIN = 14   # Exemple: 6h (06:00)
# → Les incidents sont créés entre 20h et 6h du matin

# ============================================================================
# ZONE PRIVÉE - Heures d'accès autorisées
# ============================================================================
# Pendant ces heures, l'accès est autorisé si la personne est reconnue
# Format: heure de début, heure de fin (0-23)
ZONE_PRIVEE_HEURE_DEBUT = 10  # Exemple: 8h (08:00)
ZONE_PRIVEE_HEURE_FIN = 18    # Exemple: 18h (18:00)
# → Accès autorisé entre 8h et 18h

# ============================================================================
# NOTES
# ============================================================================
# - Les heures doivent être entre 0 et 23
# - Pour les plages qui dépassent minuit (ex: 22h-6h), le système gère automatiquement
# - Les valeurs par défaut sont:
#   * Zone principale: 22h-6h
#   * Zone privée: 8h-18h





