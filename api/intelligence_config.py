"""
Configuration des règles métier pour l'intelligence contextuelle
Peut être surchargée dans settings.py
"""

# ============================================================================
# RÈGLES D'INTRUSION
# ============================================================================

# Zones restreintes (mots-clés dans le nom/location de la caméra)
RESTRICTED_ZONES = [
    'serveurs',
    'archives',
    'labo',
    'laboratoire',
    'bureau_direction',
    'salle_serveurs',
    'coffre',
    'armurerie'
]

# Heures après lesquelles une personne = intrusion potentielle
AFTER_HOURS_START = 18  # 18h00
AFTER_HOURS_END = 8     # 8h00

# Heures critiques (nuit) - intrusion = toujours suspect
CRITICAL_HOURS_START = 22  # 22h00
CRITICAL_HOURS_END = 6     # 6h00

# Confiance minimum pour considérer une intrusion
INTRUSION_MIN_CONFIDENCE = 0.6

# Personnel autorisé (peut être étendu avec reconnaissance faciale)
ALLOWED_PERSONNEL = []  # IDs ou patterns à reconnaître


# ============================================================================
# RÈGLES OBJETS ABANDONNÉS
# ============================================================================

# Durée minimum avant de considérer un objet comme abandonné (minutes)
ABANDONED_MIN_DURATION = 5

# Emplacements sensibles où un objet abandonné = alerte haute
SENSITIVE_LOCATIONS = [
    'entrée',
    'entree',
    'couloir_principal',
    'hall',
    'accueil',
    'réception',
    'reception'
]

# Types d'objets à surveiller pour abandon
ABANDONED_OBJECT_TYPES = [
    'backpack',
    'briefcase',
    'handbag',
    'suitcase',
    'bag',
    'suitcase'
]

# Confiance minimum pour objet abandonné
ABANDONED_MIN_CONFIDENCE = 0.7


# ============================================================================
# RÈGLES COMPORTEMENT SUSPECT
# ============================================================================

# Seuil de variation de direction pour mouvement erratique (0-1)
ERRATIC_MOVEMENT_THRESHOLD = 0.3

# Durée de stationnement suspect (minutes)
LOITERING_DURATION = 10

# Confiance minimum pour comportement suspect
SUSPICIOUS_MIN_CONFIDENCE = 0.8


# ============================================================================
# CONFIGURATION PAR CAMÉRA (optionnel)
# ============================================================================

# Zones par caméra (peut être configuré dans la BD)
CAMERA_ZONES = {
    # Exemple:
    # 1: ['serveurs', 'archives'],
    # 2: ['entrée', 'hall']
}


# ============================================================================
# SEUILS GLOBAUX
# ============================================================================

# Confiance minimum globale pour créer un incident
GLOBAL_MIN_CONFIDENCE = 0.5

# Durée de tracking comportemental (heures)
TRACKING_TIMEOUT_HOURS = 1





















