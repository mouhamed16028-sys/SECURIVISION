# 📘 GUIDE D'UTILISATION - ENDPOINTS API

## 🌐 ENDPOINTS DISPONIBLES

### 1. **Webhook IA - Détections** ✅
```
POST /api/ia/detections/
```
**Objectif** : Recevoir les détections de l'IA

**Format** :
```json
{
    "camera_id": 1,
    "detection_type": "intrusion",
    "confidence": 0.95,
    "description": "Description",
    "timestamp": "2024-01-15T14:30:00Z"
}
```

**Test PowerShell** :
```powershell
$body = '{"camera_id": 1, "detection_type": "intrusion", "confidence": 0.95, "description": "Test", "timestamp": "2024-01-15T14:30:00Z"}'
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ia/detections/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
```

---

### 2. **Synchronisation Milestone - Caméras** ✅
```
POST /api/milestone/cameras/sync/
```
**Objectif** : Synchroniser les caméras depuis Milestone

**Format** :
```json
{
    "cameras": [
        {
            "name": "Caméra Test",
            "ip_address": "192.168.1.100",
            "location": "Emplacement",
            "status": "active"
        }
    ]
}
```

**Test PowerShell** :
```powershell
$body = @{
    cameras = @(
        @{
            name = "Caméra Test"
            ip_address = "192.168.1.200"
            location = "Test"
            status = "active"
        }
    )
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/milestone/cameras/sync/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
```

---

### 3. **API REST - Caméras** ✅
```
GET /api/cameras/          # Liste toutes les caméras
GET /api/cameras/{id}/     # Détails d'une caméra
POST /api/cameras/         # Créer une caméra
PUT /api/cameras/{id}/     # Mettre à jour
DELETE /api/cameras/{id}/  # Supprimer
```

### 4. **API REST - Incidents** ✅
```
GET /api/incidents/        # Liste tous les incidents
GET /api/incidents/{id}/   # Détails d'un incident
```

### 5. **API REST - Alertes** ✅
```
GET /api/alerts/           # Liste toutes les alertes
GET /api/alerts/{id}/      # Détails d'une alerte
```

---

## 🔧 DÉMARRAGE DU SERVEUR

### Option 1 : Terminal VS Code
1. Ouvrir le terminal dans VS Code (Ctrl + `)
2. Taper :
```powershell
cd C:\Users\DIOP\SECURIVISION
.\venv\Scripts\python manage.py runserver
```

### Option 2 : PowerShell
1. Ouvrir PowerShell
2. Taper :
```powershell
cd C:\Users\DIOP\SECURIVISION
.\venv\Scripts\python manage.py runserver
```

---

## 🧪 TESTS RAPIDES

### Tests IA Webhook
```powershell
.\test_webhook.ps1
```

### Tests Milestone Sync
```powershell
.\test_milestone_sync.ps1
```

---

## 🎯 UTILISATION DANS VS CODE

### 1. Ouvrir le projet
```powershell
code C:\Users\DIOP\SECURIVISION
```

### 2. Terminal dans VS Code
- **Ctrl + `** : Ouvrir le terminal
- **Ctrl + Shift + `** : Nouveau terminal

### 3. Exécuter des commandes
Dans le terminal VS Code, tapez vos commandes PowerShell.

### 4. Tester les endpoints
Utilisez les commandes dans le terminal VS Code ou créez un fichier `.ps1` et exécutez-le.

---

## 📝 EXEMPLE D'UTILISATION DANS VS CODE

### Scénario : Tester la synchronisation Milestone

1. **Démarrer le serveur** (dans le terminal VS Code)
```powershell
cd C:\Users\DIOP\SECURIVISION
.\venv\Scripts\python manage.py runserver
```

2. **Dans un autre terminal** (Ctrl + Shift + `)
```powershell
cd C:\Users\DIOP\SECURIVISION
.\test_milestone_sync.ps1
```

---

## 🐛 DÉPANNAGE

### "Impossible de se connecter au serveur distant"
➡️ Le serveur Django n'est pas démarré. Exécutez `.\venv\Scripts\python manage.py runserver`

### "404 Not Found"
➡️ Vérifiez que le serveur a été redémarré après modification des fichiers
➡️ Vérifiez l'URL exacte
➡️ Vérifiez que la route existe dans `api/urls.py`

### "500 Internal Server Error"
➡️ Consultez les logs dans la console Django
➡️ Vérifiez que la base de données est bien migrée : `python manage.py migrate`

---

## 📚 DOCUMENTATION

- **Admin Django** : http://127.0.0.1:8000/admin/
- **API Browser** : http://127.0.0.1:8000/api/
- **Logs** : Console Django

---

## ✅ ENDPOINTS FONCTIONNELS

- ✅ `/api/cameras/` - CRUD Caméras
- ✅ `/api/incidents/` - CRUD Incidents  
- ✅ `/api/alerts/` - CRUD Alertes
- ✅ `/api/ia/detections/` - Webhook IA
- ✅ `/api/milestone/cameras/sync/` - Sync Milestone

