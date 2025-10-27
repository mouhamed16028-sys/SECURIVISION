# 🚀 Déploiement sur Railway - SECURIVISION API

## ✅ Configuration terminée

Tous les fichiers nécessaires pour le déploiement sur Railway sont prêts !

## 📁 Fichiers créés

### 1. **requirements.txt**
Dépendances Python optimisées pour la production

### 2. **runtime.txt**
Version Python (3.11.0)

### 3. **Procfile**
Commande de démarrage pour Railway

### 4. **railway.json**
Configuration du build et du déploiement

### 5. **backend/production.py**
Settings de production sécurisés

### 6. **backend/settings.py** (modifié)
Détection automatique de l'environnement Railway

## 📋 Étapes de déploiement

### 1. Préparer le projet Git

```bash
# Initialiser Git si pas déjà fait
git init

# Ajouter tous les fichiers
git add .

# Créer un commit initial
git commit -m "Initial commit - Ready for Railway deployment"

# Ajouter un remote (optionnel)
git remote add origin <votre-repo-url>
```

### 2. Créer un compte Railway

1. Aller sur https://railway.app
2. Se connecter avec GitHub/GitLab
3. Cliquer sur "New Project"
4. Choisir "Deploy from GitHub repo" ou "Empty Project"

### 3. Connecter le dépôt

**Option A : Via GitHub**
1. Dans Railway, cliquer "New Project" → "Deploy from GitHub repo"
2. Autoriser Railway à accéder à votre repo
3. Sélectionner le dépôt SECURIVISION
4. Railway détectera automatiquement Python et Django

**Option B : Upload direct**
1. Créer un "New Project" → "Empty Project"
2. Aller dans "Settings" → "Source"
3. Uploader votre code ou connecter Git

### 4. Ajouter PostgreSQL

Dans le dashboard Railway :
1. Cliquer "New" → "Database" → "PostgreSQL"
2. Railway créera automatiquement :
   - Variable d'environnement `DATABASE_URL`
   - Base de données PostgreSQL prête à l'emploi

### 5. Configurer les variables d'environnement

Dans Railway, aller dans votre service → "Variables" :

```
DEPLOYMENT=production
SECRET_KEY=<votre-clé-secrète-django>
ALLOWED_HOSTS=<votre-domaine-railway>.railway.app
CORS_ALLOWED_ORIGINS=https://votre-frontend.com
```

**Générer SECRET_KEY** :
```python
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 6. Déployer

Railway déploiera automatiquement à chaque commit !

**Ou en manuel** :
1. Dans Railway, aller dans "Settings"
2. Cliquer "Deploy" → Railway lancera le build

### 7. Exécuter les migrations

Après le déploiement, dans Railway :

1. Aller dans le service Django
2. Cliquer "New Terminal"
3. Exécuter :
```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

## 🎯 Vérification du déploiement

### 1. Vérifier les endpoints

Votre API sera accessible sur :
```
https://votre-projet.railway.app/
```

**Endpoints disponibles** :
- `https://votre-projet.railway.app/swagger/` - Documentation Swagger
- `https://votre-projet.railway.app/redoc/` - Documentation ReDoc
- `https://votre-projet.railway.app/api/auth/token/` - Authentification JWT
- `https://votre-projet.railway.app/api/cameras/` - API Caméras
- `https://votre-projet.railway.app/api/incidents/` - API Incidents
- `https://votre-projet.railway.app/api/alerts/` - API Alertes

### 2. Tester l'API

```bash
# Obtenir un token
curl -X POST https://votre-projet.railway.app/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "votre-mot-de-passe"}'

# Utiliser le token
curl https://votre-projet.railway.app/api/cameras/ \
  -H "Authorization: Bearer VOTRE_ACCESS_TOKEN"
```

## 🔧 Configuration avancée

### Ajouter un domaine personnalisé

1. Dans Railway, aller "Settings" → "Domains"
2. Cliquer "Generate Domain" ou "Custom Domain"
3. Ajouter le domaine au `ALLOWED_HOSTS`

### Variables d'environnement recommandées

```
DEPLOYMENT=production
SECRET_KEY=<généré>
ALLOWED_HOSTS=*.railway.app,votre-domaine.com
CORS_ALLOWED_ORIGINS=https://votre-frontend.com
DATABASE_URL=<automatique depuis PostgreSQL>
```

### Monitoring

Railway fournit automatiquement :
- **Logs en temps réel** dans le dashboard
- **Métriques** (CPU, RAM, Network)
- **Alertes** en cas de problème

## 🐛 Troubleshooting

### Erreur : "Module not found"
**Solution** : Vérifier que `requirements.txt` contient toutes les dépendances

### Erreur : "Database connection failed"
**Solution** : Vérifier que PostgreSQL est ajouté comme service

### Erreur : "Static files not found"
**Solution** : Ajouter `collectstatic` dans railway.json :
```json
{
  "build": {
    "buildCommand": "python manage.py collectstatic --noinput"
  }
}
```

### Erreur : "CSRF verification failed"
**Solution** : Ajouter le domaine dans `ALLOWED_HOSTS`

## 📊 Architecture Railway

```
SECURIVISION/
├── Web Service (Django)
│   ├── Instance 1
│   └── Instance 2 (scale up)
└── PostgreSQL
    └── Base de données
```

## 🔒 Sécurité

### ✅ Configurations activées

- ✅ DEBUG désactivé en production
- ✅ SECURE_SSL_REDIRECT
- ✅ HTTPS forcé
- ✅ Cookies sécurisés
- ✅ CORS configuré
- ✅ Rate limiting (via Railway)

### ⚠️ Actions importantes

1. **Changer SECRET_KEY** en production
2. **Restreindre CORS_ALLOWED_ORIGINS** à votre domaine
3. **Activer les backups PostgreSQL** dans Railway
4. **Configurer monitoring** (Sentry, LogRocket, etc.)

## 💰 Coûts Railway

- **Gratuit** : $5 crédit/mois (suffisant pour débuter)
- **Dev** : $5/mois pour 500h
- **Starter** : $20/mois pour usage normal

## 📈 Évolutivité

### Scale Up

Dans Railway Settings :
- Augmenter CPU/RAM selon les besoins
- Activer auto-scaling

### Scale Out

1. Dans Settings → "Scaling"
2. Configurer le nombre d'instances
3. Railway gère le load balancing automatiquement

## ✅ Checklist de déploiement

- [ ] Code commité sur Git
- [ ] Projet créé sur Railway
- [ ] PostgreSQL ajouté
- [ ] Variables d'environnement configurées
- [ ] Migrations exécutées
- [ ] Superuser créé
- [ ] Tests passés
- [ ] Domain configuré (optionnel)
- [ ] Monitoring activé
- [ ] Backups PostgreSQL activés

## 🎉 Déploiement réussi !

Votre API SECURIVISION est maintenant en ligne et accessible ! 🚀

### Prochaines étapes

1. **Connecter le frontend** à votre API Railway
2. **Configurer les webhooks** Milestone et IA
3. **Ajouter monitoring** (Sentry, LogRocket)
4. **Optimiser** les performances
5. **Scale up** selon l'usage

---

**Support** : https://docs.railway.app
**Dashboard** : https://railway.app/dashboard

