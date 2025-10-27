# 🔐 Authentification JWT - SECURIVISION API

## ✅ Configuration terminée

L'authentification JWT avec `djangorestframework-simplejwt` est maintenant configurée et fonctionnelle.

## 📍 URLs JWT

### Obtenir un token d'accès
```http
POST http://localhost:8000/api/auth/token/

Body (JSON):
{
    "username": "votre_username",
    "password": "votre_password"
}

Response:
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

### Rafraîchir un token
```http
POST http://localhost:8000/api/auth/token/refresh/

Body (JSON):
{
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}

Response:
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

## 🔧 Ce qui a été configuré

### 1. Installation
```bash
pip install djangorestframework-simplejwt
```

### 2. `backend/urls.py`
```python
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    # ...
    path('api/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    # ...
]
```

### 3. `backend/settings.py`
```python
INSTALLED_APPS = [
    # ...
    'rest_framework',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
}
```

### 4. `api/views.py`
Les ViewSets principaux requièrent maintenant l'authentification JWT :
- `CameraViewSet` - ✅ Authentication requise
- `IncidentViewSet` - ✅ Authentication requise
- `AlertViewSet` - ✅ Authentication requise

Les webhooks restent publics (AllowAny) :
- `receive_ia_detection` - 🌐 Public
- `sync_milestone_cameras` - 🌐 Public

## 🔑 Utilisation

### 1. Obtenir un token
```bash
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "admin"}'
```

### 2. Utiliser le token
```bash
curl http://localhost:8000/api/cameras/ \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
```

### 3. Rafraîchir le token
```bash
curl -X POST http://localhost:8000/api/auth/token/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "votre_refresh_token"}'
```

## 📝 Créer un utilisateur de test

```bash
python manage.py createsuperuser
```

Ou via le shell Python :
```python
python manage.py shell
>>> from django.contrib.auth.models import User
>>> User.objects.create_user('testuser', 'test@example.com', 'password123')
```

## 🎯 Endpoints

### Authentification requise ❌➡️✅
- `GET /api/cameras/` - Liste des caméras
- `POST /api/cameras/` - Créer une caméra
- `GET /api/incidents/` - Liste des incidents
- `POST /api/incidents/` - Créer un incident
- `GET /api/alerts/` - Liste des alertes
- `POST /api/alerts/` - Créer une alerte

### Accès public 🌐
- `POST /api/ia/detections/` - Webhook IA
- `POST /api/milestone/cameras/sync/` - Webhook Milestone
- `GET /swagger/` - Documentation Swagger
- `GET /admin/` - Interface admin

## 🛡️ Sécurité

### Durée des tokens
- **Access Token** : 60 minutes
- **Refresh Token** : 24 heures
- **Rotation** : Activée (auto-rotation des refresh tokens)

### Header d'authentification
```
Authorization: Bearer <token>
```

## 🧪 Tester avec Swagger

1. Ouvrir http://localhost:8000/swagger/
2. Cliquer sur l'icône "🔒 Authorize"
3. Entrer `Bearer <votre_token>`
4. Tous les endpoints protégés sont maintenant accessibles

## 📊 Exemple complet

```python
import requests

# 1. Obtenir un token
response = requests.post(
    'http://localhost:8000/api/auth/token/',
    json={'username': 'admin', 'password': 'admin'}
)
tokens = response.json()
access_token = tokens['access']

# 2. Utiliser le token
headers = {'Authorization': f'Bearer {access_token}'}
response = requests.get('http://localhost:8000/api/cameras/', headers=headers)
cameras = response.json()
print(cameras)

# 3. Rafraîchir le token si nécessaire
refresh_response = requests.post(
    'http://localhost:8000/api/auth/token/refresh/',
    json={'refresh': tokens['refresh']}
)
new_access = refresh_response.json()['access']
```

## ✅ Résultat

Votre API est maintenant sécurisée avec JWT ! 🎉

Tous les endpoints principaux nécessitent une authentification, tandis que les webhooks restent accessibles pour les appels externes.

