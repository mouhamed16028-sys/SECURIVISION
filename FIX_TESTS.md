# 🔧 CORRECTION DES TESTS - SECURIVISION

## ✅ Corrections apportées

### 1. **Nouveaux endpoints API pour les tests**
- `POST /api/test/run/` - Exécute un test automatique (intrusion, abandon, ou tous)
- `GET /api/test/available/` - Liste les tests disponibles

### 2. **Amélioration de `test_scenarios.py`**
- ✅ Création automatique d'une caméra de test si aucune n'existe
- ✅ Configuration automatique de la zone restreinte pour les tests d'intrusion
- ✅ Messages d'erreur détaillés avec diagnostic
- ✅ Meilleure gestion des cas d'erreur

### 3. **Problèmes corrigés**
- ❌ **Avant** : Les tests échouaient si aucune caméra n'était en zone restreinte
- ✅ **Après** : Les tests créent automatiquement une caméra de test si nécessaire

- ❌ **Avant** : Messages d'erreur peu informatifs
- ✅ **Après** : Messages détaillés avec diagnostic complet

---

## 🚀 Comment utiliser les tests maintenant

### Méthode 1 : Via l'API (Recommandé)

```bash
# Test d'intrusion
curl -X POST http://127.0.0.1:8000/api/test/run/ \
  -H "Content-Type: application/json" \
  -d '{"test_type": "intrusion"}'

# Test d'abandon
curl -X POST http://127.0.0.1:8000/api/test/run/ \
  -H "Content-Type: application/json" \
  -d '{"test_type": "abandon"}'

# Tous les tests
curl -X POST http://127.0.0.1:8000/api/test/run/ \
  -H "Content-Type: application/json" \
  -d '{"test_type": "all"}'

# Voir les tests disponibles
curl http://127.0.0.1:8000/api/test/available/
```

### Méthode 2 : Via Python

```python
python manage.py shell

from api.test_scenarios import test_scenarios

# Test intrusion
result = test_scenarios.run_intrusion_test()
print(result)

# Test abandon
result = test_scenarios.run_abandon_test()
print(result)

# Tous les tests
result = test_scenarios.run_all_tests()
print(result)
```

### Méthode 3 : Via le Dashboard

1. Aller sur : `http://127.0.0.1:8000/dashboard/test-simulator/`
2. Cliquer sur "🌙 Test Intrusion Nuit"
3. Utiliser le bouton "Exécuter test" (à ajouter dans le frontend)

---

## 🔍 Diagnostic des problèmes

Si un test échoue, le message d'erreur inclut maintenant un diagnostic détaillé :

```json
{
  "status": "warning",
  "message": "⚠️ Aucun incident créé - Vérifiez les règles métier",
  "diagnostic": {
    "heure_simulee": "22h",
    "est_heure_critique": true,
    "est_zone_restreinte": true,
    "camera_location": "Zone restreinte - Serveurs",
    "camera_status": "active",
    "detection_confidence": 0.85,
    "conditions_requises": {
      "heure_critique_22h_6h": true,
      "zone_restreinte": true,
      "confiance_min_0.6": true
    }
  }
}
```

---

## 📋 Conditions pour qu'un test réussisse

### Test d'intrusion
- ✅ Heure simulée entre 22h et 6h (heures critiques)
- ✅ Caméra dans une zone restreinte (contient "serveur" ou "restreint" dans location)
- ✅ Détection de type "person" avec confiance >= 0.6
- ✅ Caméra active

### Test d'abandon
- ✅ Objet détecté (backpack, briefcase, etc.)
- ✅ Objet suivi pendant au moins 5 minutes
- ✅ Confiance >= 0.7

---

## 🛠️ Dépannage

### Problème : "Aucune caméra active disponible"
**Solution** : Le système crée maintenant automatiquement une caméra de test.

### Problème : "Aucun incident créé"
**Solution** : Vérifiez le diagnostic dans la réponse. Assurez-vous que :
1. L'heure simulée est correcte (22h-6h pour intrusion)
2. La caméra est dans une zone restreinte
3. La confiance de détection est >= 0.6

### Problème : "Erreur serveur"
**Solution** : Vérifiez les logs Django pour plus de détails :
```bash
python manage.py runserver --verbosity 2
```

---

## 📝 Exemple de réponse réussie

```json
{
  "status": "success",
  "message": "✅ Test intrusion réussi - Incident créé",
  "incident_type": "intrusion",
  "description": "Personne en zone restreinte (Zone restreinte - Serveurs) pendant heures critiques (22h)",
  "severity": "HIGH"
}
```

---

*Fichier de correction des tests - SECURIVISION*



















