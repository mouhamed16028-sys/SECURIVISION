# 🚀 Documentation Swagger - SECURIVISION API

## ✅ Configuration terminée

La documentation automatique de votre API est maintenant configurée avec **drf-yasg**.

## 📍 URLs disponibles

### Swagger UI (Interface interactive)
```
http://localhost:8000/swagger/
```

### ReDoc (Documentation classique)
```
http://localhost:8000/redoc/
```

### JSON Schema (Format brut)
```
http://localhost:8000/swagger.json
```

## 🎯 Endpoints documentés

Tous vos endpoints sont automatiquement documentés :

### 1. Caméras
- **GET** `/api/cameras/` - Liste toutes les caméras
- **POST** `/api/cameras/` - Créer une caméra
- **GET** `/api/cameras/{id}/` - Détails d'une caméra
- **PUT** `/api/cameras/{id}/` - Modifier une caméra
- **DELETE** `/api/cameras/{id}/` - Supprimer une caméra

### 2. Incidents
- **GET** `/api/incidents/` - Liste tous les incidents
- **POST** `/api/incidents/` - Créer un incident
- **GET** `/api/incidents/{id}/` - Détails d'un incident
- **PUT** `/api/incidents/{id}/` - Modifier un incident
- **DELETE** `/api/incidents/{id}/` - Supprimer un incident

### 3. Alertes
- **GET** `/api/alerts/` - Liste toutes les alertes
- **POST** `/api/alerts/` - Créer une alerte
- **GET** `/api/alerts/{id}/` - Détails d'une alerte
- **PUT** `/api/alerts/{id}/` - Modifier une alerte
- **DELETE** `/api/alerts/{id}/` - Supprimer une alerte

### 4. Webhooks IA
- **POST** `/api/ia/detections/` - Recevoir les détections de l'IA

### 5. Synchronisation Milestone
- **POST** `/api/milestone/cameras/sync/` - Synchroniser les caméras

## 🔧 Ce qui a été configuré

### 1. Installation
```bash
pip install drf-yasg
```

### 2. `backend/settings.py`
```python
INSTALLED_APPS = [
    # ...
    'drf_yasg',  # ✅ Ajouté
    'api',
]
```

### 3. `backend/urls.py`
- Configuration de `schema_view` avec métadonnées
- Ajout des routes `/swagger/` et `/redoc/`

### 4. `api/views.py`
- Ajout de docstrings détaillées pour tous les ViewSets
- Annotations Swagger pour les webhooks IA et Milestone

## 🎨 Fonctionnalités Swagger

### Filtrage & Recherche
Tous les endpoints supportent :
- **Filtrage par champs** (ex: `?status=active`)
- **Recherche** (ex: `?search=camera1`)
- **Tri** (ex: `?ordering=-timestamp`)

### Test dans Swagger
1. Ouvrez `http://localhost:8000/swagger/`
2. Cliquez sur un endpoint
3. Cliquez sur "Try it out"
4. Remplissez les paramètres
5. Cliquez sur "Execute"
6. Voir la réponse en direct ! 🎉

## 📝 Personnalisation

Pour modifier les informations de l'API, éditez `backend/urls.py` :

```python
schema_view = get_schema_view(
   openapi.Info(
      title="SECURIVISION API",  # ← Votre titre
      default_version='v1',
      description="API de documentation...",  # ← Votre description
      contact=openapi.Contact(email="contact@secuvision.com"),  # ← Votre email
      # ...
   ),
   # ...
)
```

## 🔒 Sécurité (Production)

Pour la production, ajoutez dans `settings.py` :

```python
# Désactiver Swagger en production
SWAGGER_ENABLED = DEBUG

if not SWAGGER_ENABLED:
    INSTALLED_APPS.remove('drf_yasg')
```

## 📚 Exemples d'utilisation

### Test d'un endpoint via Swagger

1. **Ouvrir Swagger** : http://localhost:8000/swagger/
2. **Trouver l'endpoint** : `/api/cameras/`
3. **Cliquer sur "Try it out"**
4. **Body pour créer une caméra** :
```json
{
  "name": "Caméra Parking A",
  "ip_address": "192.168.1.100",
  "location": "Parking niveau -1",
  "status": "active"
}
```
5. **Cliquer "Execute"**
6. **Voir la réponse** avec l'ID créé !

## ✅ Tout est prêt !

Votre API est maintenant documentée et testable via Swagger. Profitez bien ! 🎉

