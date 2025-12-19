# Configuration des Plages Horaires

## 📍 Emplacement simple pour modifier les heures

**Fichier** : `config/zone_hours.py`

## 🎯 Comment modifier

1. Ouvrez le fichier `config/zone_hours.py`
2. Modifiez les valeurs suivantes :

```python
# Zone Principale - Heures critiques
ZONE_PRINCIPALE_HEURE_DEBUT = 20  # Changez cette valeur (0-23)
ZONE_PRINCIPALE_HEURE_FIN = 6     # Changez cette valeur (0-23)

# Zone Privée - Heures d'accès autorisées
ZONE_PRIVEE_HEURE_DEBUT = 8   # Changez cette valeur (0-23)
ZONE_PRIVEE_HEURE_FIN = 18    # Changez cette valeur (0-23)
```

3. Redémarrez le serveur Django

## 📋 Exemples

### Exemple 1 : Zone principale 18h-8h
```python
ZONE_PRINCIPALE_HEURE_DEBUT = 18
ZONE_PRINCIPALE_HEURE_FIN = 8
```

### Exemple 2 : Zone privée 7h-19h
```python
ZONE_PRIVEE_HEURE_DEBUT = 7
ZONE_PRIVEE_HEURE_FIN = 19
```

## ⚠️ Important

- Les heures doivent être entre **0 et 23**
- Pour les plages qui dépassent minuit (ex: 22h-6h), le système gère automatiquement
- **Redémarrez le serveur Django** après modification







