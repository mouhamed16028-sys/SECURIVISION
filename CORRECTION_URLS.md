# Correction des URLs Zone Privée

## Problème
Les endpoints `/api/private-zone/authorized-persons/` retournent 404.

## Solution

### 1. Redémarrer le serveur Django
Les nouvelles URLs nécessitent un redémarrage du serveur :

```bash
# Arrêter le serveur (Ctrl+C)
# Puis redémarrer
python manage.py runserver
```

### 2. URLs disponibles

Une fois le serveur redémarré, les URLs suivantes seront disponibles :

#### ViewSets (CRUD complet)
- `GET /api/private-zone/authorized-persons/` - Liste des personnes autorisées
- `POST /api/private-zone/authorized-persons/` - Créer une personne
- `GET /api/private-zone/authorized-persons/{id}/` - Détails d'une personne
- `PUT /api/private-zone/authorized-persons/{id}/` - Modifier une personne
- `PATCH /api/private-zone/authorized-persons/{id}/` - Modifier partiellement
- `DELETE /api/private-zone/authorized-persons/{id}/` - Supprimer une personne

- `GET /api/private-zone/face-encodings/` - Liste des encodages
- `POST /api/private-zone/face-encodings/` - Créer un encodage
- `GET /api/private-zone/face-encodings/{id}/` - Détails d'un encodage
- `DELETE /api/private-zone/face-encodings/{id}/` - Supprimer un encodage

- `GET /api/private-zone/access-attempts/` - Liste des tentatives (ViewSet)
- `GET /api/private-zone/access-attempts/{id}/` - Détails d'une tentative

#### Endpoints fonctionnels
- `GET /api/private-zone/stats/` - Statistiques complètes
- `GET /api/private-zone/persons/` - Liste simplifiée avec encodages
- `GET /api/private-zone/access-attempts/recent/` - Tentatives récentes

### 3. Test rapide

Après redémarrage, tester avec :

```bash
# Test 1: Liste des personnes
curl http://localhost:8000/api/private-zone/authorized-persons/

# Test 2: Statistiques
curl http://localhost:8000/api/private-zone/stats/

# Test 3: Tentatives récentes
curl http://localhost:8000/api/private-zone/access-attempts/recent/
```

### 4. Vérification dans Swagger

1. Aller sur `http://localhost:8000/swagger/`
2. Chercher "private-zone" dans la recherche
3. Les endpoints devraient apparaître sous "Zone Privée"

## Note importante

Si les URLs ne fonctionnent toujours pas après redémarrage :

1. Vérifier que `cameras` est dans `INSTALLED_APPS` dans `settings_dev.py`
2. Vérifier que le fichier `cameras/urls.py` existe
3. Vérifier les logs du serveur pour les erreurs d'import


