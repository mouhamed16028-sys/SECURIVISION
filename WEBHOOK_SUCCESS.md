# ✅ WEBOOK IA FONCTIONNEL

## RÉSULTATS DES TESTS

Le webhook `/api/ia/detections/` fonctionne correctement !

### Tests réussis :
✅ Test 1 : Détection intrusion - Incident ID 3 créé, Alerte ID 3 créée
✅ Test 2 : Détection mouvement - Incident ID 4 créé, Alerte ID 4 créée  
✅ Test 3 : Validation des erreurs - Erreur 400 quand champs manquants

## 🚀 COMMANDES DE TEST

### Test simple (PowerShell) :
```powershell
$body = '{"camera_id": 1, "detection_type": "intrusion", "confidence": 0.95, "description": "Test", "timestamp": "2024-01-15T14:30:00Z"}'
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/ia/detections/" -Method POST -Headers @{"Content-Type"="application/json"} -Body $body
```

### Tous les tests :
```powershell
.\test_webhook.ps1
```

## 📝 FORMAT ACCEPTÉ

```json
{
    "camera_id": 1,
    "detection_type": "motion|intrusion|object|fire",
    "confidence": 0.95,
    "description": "Description de la détection",
    "timestamp": "2024-01-15T14:30:00Z"
}
```

## 🔍 VÉRIFICATION DES DONNÉES

Pour vérifier les incidents et alertes créés :

1. **Via l'admin Django** : http://127.0.0.1:8000/admin/
2. **Via l'API REST** :
   - Incidents : http://127.0.0.1:8000/api/incidents/
   - Alertes : http://127.0.0.1:8000/api/alerts/

## 🎯 NIVEAUX D'ALERTE

Le webhook crée automatiquement des alertes selon la confiance :
- **high** : confidence > 0.9
- **medium** : 0.7 < confidence ≤ 0.9
- **low** : confidence ≤ 0.7

## 📊 LOGS

Les logs sont affichés dans la console Django avec :
- Réception des données
- Vérification des champs
- Création des incidents
- Création des alertes

