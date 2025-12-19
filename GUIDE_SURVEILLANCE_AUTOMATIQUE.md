# Guide de Surveillance Automatique

## 🎯 Surveillance Automatique Activée

Le système surveille maintenant **automatiquement** dès le démarrage de Django !

## 🚀 Démarrage Automatique

### Option 1 : Démarrage avec Django (RECOMMANDÉ)

La surveillance démarre **automatiquement** quand vous lancez le serveur Django :

```bash
python manage.py runserver
```

La surveillance tourne en arrière-plan et crée des incidents automatiquement.

### Option 2 : Commande Management

Vous pouvez aussi démarrer/arrêter manuellement :

```bash
# Démarrer la surveillance
python manage.py start_surveillance

# Arrêter la surveillance
python manage.py start_surveillance --stop

# Vérifier le statut
python manage.py start_surveillance --status

# Utiliser une caméra spécifique
python manage.py start_surveillance --camera 1
```

## ⚙️ Configuration

Dans `backend/settings_dev.py` :

```python
# Activer/désactiver la surveillance automatique
AUTOMATIC_SURVEILLANCE_ENABLED = True  # False pour désactiver

# Index de la caméra USB
AUTOMATIC_SURVEILLANCE_CAMERA_INDEX = 0  # 0, 1, 2, ...

# Intervalle d'analyse (toutes les N frames)
AUTOMATIC_SURVEILLANCE_FRAME_INTERVAL = 10
```

## 📊 Fonctionnement

1. **Démarrage automatique** : La surveillance démarre 2 secondes après le démarrage de Django
2. **Détection continue** : Analyse toutes les 10 frames (configurable)
3. **Création d'incidents** : Crée automatiquement des incidents dans la base de données
4. **Protection anti-spam** : Maximum 1 incident par minute par caméra

## 🔍 Vérification

### Vérifier que la surveillance est active

```bash
python manage.py start_surveillance --status
```

### Vérifier les incidents créés

```bash
python manage.py shell
```

```python
from api.models import Incident
from django.utils import timezone
from datetime import timedelta

# Incidents des dernières heures
recent = Incident.objects.filter(
    timestamp__gte=timezone.now() - timedelta(hours=1)
)
print(f"Incidents (1h): {recent.count()}")

for inc in recent[:5]:
    print(f"{inc.incident_type} - {inc.timestamp} - {inc.description}")
```

## 🛠️ Dépannage

### La surveillance ne démarre pas

1. **Vérifier les logs** :
   ```bash
   python manage.py runserver
   # Cherchez les messages de surveillance dans les logs
   ```

2. **Vérifier YOLO** :
   ```bash
   python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
   ```

3. **Vérifier les caméras** :
   ```bash
   python scripts/diagnostic_surveillance.py
   ```

### Aucun incident créé

1. **Vérifier les heures** :
   - Zone Principale : incidents seulement 22h-6h
   - Zone Privée : incidents si personne non autorisée

2. **Vérifier la confiance** :
   - Seuil minimum : 60% (0.6)
   - Si détection < 60%, aucun incident

3. **Vérifier les logs** :
   Les logs Django affichent pourquoi aucun incident n'est créé :
   ```
   "Zone Principale: Heures normales (14h), pas d'incident"
   ```

### Arrêter la surveillance

```bash
# Option 1 : Commande
python manage.py start_surveillance --stop

# Option 2 : Arrêter le serveur Django
# Ctrl+C dans le terminal où runserver tourne
```

## 📝 Logs

Les logs de surveillance apparaissent dans les logs Django :

```
✅ Surveillance automatique démarrée (caméra USB 0)
🚨 INCIDENT #1 créé!
   Type: INTRUSION_NOCTURNE
   Sévérité: high
   Caméra: CAMERA ECAMX 1 (USB)
   Zone: Zone Principale
```

## 🎯 Avantages

✅ **Automatique** : Pas besoin de lancer manuellement  
✅ **En arrière-plan** : Tourne sans bloquer Django  
✅ **Robuste** : Gestion d'erreurs et reprise automatique  
✅ **Configurable** : Facile à activer/désactiver  
✅ **Efficace** : Analyse toutes les N frames pour performance  

## 🔄 Redémarrage

Pour redémarrer la surveillance après modification :

```bash
# Arrêter
python manage.py start_surveillance --stop

# Redémarrer
python manage.py start_surveillance
```

Ou simplement redémarrer le serveur Django :

```bash
# Ctrl+C pour arrêter
python manage.py runserver  # Redémarre avec surveillance
```

## ⚠️ Notes Importantes

1. **Thread Daemon** : La surveillance tourne dans un thread daemon qui s'arrête avec Django
2. **Performance** : Analyse toutes les 10 frames par défaut (ajustable)
3. **Base de données** : Les incidents sont créés directement dans la base
4. **Caméra** : Utilise la première caméra active par défaut

## 🚀 Prochaines Étapes

1. ✅ Démarrer Django : `python manage.py runserver`
2. ✅ Vérifier le statut : `python manage.py start_surveillance --status`
3. ✅ Vérifier les incidents dans le dashboard
4. ✅ Configurer selon vos besoins dans `settings_dev.py`






