# Guide de Démarrage de la Surveillance

## 🚨 Problème : Aucun incident créé

Si vous avez allumé la caméra et qu'aucun incident n'est créé, voici comment résoudre le problème.

## 🔍 Diagnostic Rapide

Exécutez d'abord le diagnostic :

```bash
python scripts/diagnostic_surveillance.py
```

Cela vous dira :
- ✅ Si les caméras sont actives
- ✅ Si YOLO fonctionne
- ✅ Si l'intelligence engine est opérationnel
- ❌ Quels sont les problèmes

## 🚀 Solution : Démarrer la Surveillance

### Option 1 : Script de Surveillance Automatique (RECOMMANDÉ)

```bash
python scripts/start_surveillance.py
```

**Ce script :**
- ✅ Ouvre la webcam automatiquement
- ✅ Détecte les personnes avec YOLO
- ✅ Traite avec l'intelligence engine
- ✅ Crée des incidents dans la base de données
- ✅ Affiche les détections en temps réel

**Options :**
```bash
# Utiliser une caméra spécifique
python scripts/start_surveillance.py --camera 1

# Limiter la durée
python scripts/start_surveillance.py --duration 30  # 30 minutes
```

### Option 2 : Test de Détection en Direct

```bash
python scripts/test_live_detection.py
```

## 📋 Vérifications Préalables

### 1. Vérifier les Caméras

```bash
python manage.py shell
```

```python
from cameras.models import Camera
cameras = Camera.objects.all()
for cam in cameras:
    print(f"{cam.name}: Active={cam.is_active}, Location={cam.location}")
```

### 2. Vérifier YOLO

```bash
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
```

### 3. Vérifier l'Heure

**Zone Principale :** Crée des incidents seulement entre **22h-6h**
**Zone Privée :** Crée des incidents si personne non autorisée

Pour tester à n'importe quelle heure, modifiez temporairement les heures dans `backend/intelligence_engine.py` :

```python
# Pour tester en journée (zone principale)
self.MAIN_ZONE_HOURS = {'start': 0, 'end': 24}  # Toujours actif
```

## 🎯 Pourquoi Aucun Incident n'est Créé ?

### Raison 1 : Heures Non Restreintes

**Zone Principale :**
- ✅ Crée incidents : 22h-6h
- ❌ Pas d'incident : 6h-22h (normal)

**Zone Privée :**
- ✅ Crée incidents : Personne non autorisée détectée
- ❌ Pas d'incident : Personne autorisée reconnue (8h-18h)

### Raison 2 : Confiance Trop Faible

Le seuil minimum est **0.6** (60%). Si la détection YOLO a moins de 60% de confiance, aucun incident n'est créé.

### Raison 3 : Service Non Actif

Le système ne surveille pas automatiquement. Vous devez :
- Soit utiliser `start_surveillance.py`
- Soit envoyer des frames via l'API `/api/yolo/analyze/`

## 🔧 Solutions

### Solution 1 : Utiliser le Script de Surveillance

```bash
python scripts/start_surveillance.py
```

Ce script active la surveillance et crée automatiquement les incidents.

### Solution 2 : Tester avec Simulation d'Heure

Modifiez temporairement `backend/intelligence_engine.py` :

```python
# Dans _interpret_main_zone, forcer la création
if confidence >= 0.5:  # Au lieu de is_restricted
    return {
        'type': 'INTRUSION_NOCTURNE',
        ...
    }
```

### Solution 3 : Vérifier les Logs

Les logs vous diront pourquoi aucun incident n'est créé :

```python
# Dans process_detection, les logs affichent :
# "Zone Principale: Heures normales (14h), pas d'incident"
```

## 📊 Vérifier les Incidents Créés

```bash
python manage.py shell
```

```python
from api.models import Incident
from django.utils import timezone
from datetime import timedelta

# Incidents aujourd'hui
today = Incident.objects.filter(
    timestamp__gte=timezone.now().replace(hour=0, minute=0)
)
print(f"Incidents aujourd'hui: {today.count()}")

# Derniers incidents
recent = Incident.objects.all()[:5]
for inc in recent:
    print(f"{inc.incident_type} - {inc.timestamp} - {inc.description}")
```

## 🎯 Test Rapide

Pour tester immédiatement :

1. **Démarrer la surveillance :**
   ```bash
   python scripts/start_surveillance.py
   ```

2. **Se placer devant la caméra**

3. **Vérifier les incidents :**
   ```bash
   python manage.py shell -c "from api.models import Incident; print(Incident.objects.count())"
   ```

## ⚠️ Important

Le système **ne surveille pas automatiquement** en arrière-plan. Vous devez :
- Soit lancer `start_surveillance.py`
- Soit intégrer l'appel à `yolo_service.analyze_frame()` dans votre application de surveillance

## 🔗 Prochaines Étapes

1. ✅ Lancer `start_surveillance.py`
2. ✅ Vérifier que des incidents sont créés
3. ✅ Vérifier le dashboard
4. ✅ Configurer la surveillance automatique (si nécessaire)






