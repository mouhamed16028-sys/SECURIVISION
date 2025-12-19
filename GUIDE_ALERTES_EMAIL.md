# Guide : Alertes Email pour Incidents

## 🎯 Vue d'Ensemble

Le système envoie **automatiquement des emails** lorsqu'un incident est détecté, avec les captures d'images en pièces jointes.

## ⚙️ Configuration

### 1. Configuration SMTP (Déjà Configurée)

Dans `backend/settings_dev.py` :

```python
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.office365.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'Mouhamed.Diop@emines.um6p.ma'
EMAIL_HOST_PASSWORD = 'fhgpjrmdhhqvxlxl'
DEFAULT_FROM_EMAIL = 'noreply@securivision.ma'
```

### 2. Activer les Notifications Email

Les notifications sont activées par défaut. Pour les configurer :

1. **Via Django Admin** :
   - Aller dans `http://localhost:8000/admin/`
   - Section **"System Settings"**
   - Cocher **"Email notifications enabled"**
   - Ajouter les destinataires (séparés par des virgules)

2. **Via Code** (si SystemSettings n'existe pas) :
   - Les emails sont envoyés par défaut à `Mouhamed.Diop@emines.um6p.ma`
   - Modifier dans `api/email_notifier.py` si nécessaire

## 📧 Fonctionnement Automatique

### Quand un Email est Envoyé

Un email est envoyé **automatiquement** quand :
- ✅ Un incident est créé dans la base de données
- ✅ Les notifications email sont activées
- ✅ Des captures sont disponibles (optionnel)

### Contenu de l'Email

**Sujet :**
```
[SECURIVISION] Incident #123 - Intrusion détectée
```

**Corps :**
```
INCIDENT DETECTE - SECURIVISION

ID Incident: 123
Référence: SEC-000123

Camera: CAMERA ECAMX 1 (USB)
Localisation: Zone Principale
Heure détection: 11/12/2024 22:30:45
Type: Intrusion détectée
Sévérité: HIGH

Description:
Personne détectée en zone principale pendant heures critiques (22h)

CAPTURES: 3 image(s) jointe(s) à cet email

- Capture 1: Séquence 1
- Capture 2: Séquence 2
- Capture 3: Séquence 3

---
SECURIVISION - Système de Surveillance Intelligente
Email envoyé automatiquement.
Ne pas répondre à cet email.
```

**Pièces Jointes :**
- Images des captures de l'incident
- Format JPEG optimisé (max 800x600)
- Nommage : `incident_123_capture_1.jpg`

## 🔔 Types d'Incidents qui Génèrent des Emails

Tous les incidents créent un email :

1. **INTRUSION_NOCTURNE** (Zone Principale, 22h-6h)
2. **INTRUSION_ZONE_PRIVEE** (Zone Privée, personne non autorisée, 8h-18h)
3. **ACCES_HORS_HEURES** (Zone Privée, personne autorisée, hors 8h-18h)
4. **INTRUSION_CRITIQUE** (Zone Privée, personne non autorisée, hors 8h-18h)

## 📋 Destinataires

### Configuration par Défaut

- **Email par défaut** : `Mouhamed.Diop@emines.um6p.ma`
- **Expéditeur** : `SECURIVISION noreply <Mouhamed.Diop@emines.um6p.ma>`

### Ajouter Plusieurs Destinataires

**Via Django Admin :**
1. Aller dans **System Settings**
2. Dans **"Email recipients"**, ajouter les emails séparés par des virgules :
   ```
   admin@example.com, security@example.com, manager@example.com
   ```

**Via Code** (si SystemSettings n'existe pas) :
Modifier `api/email_notifier.py` ligne 30 :
```python
recipients = [
    'Mouhamed.Diop@emines.um6p.ma',
    'admin@example.com',
    'security@example.com'
]
```

## 🧪 Tester l'Envoi d'Emails

### Test 1 : Créer un Incident de Test

```bash
python manage.py shell
```

```python
from api.models import Incident, Camera
from django.utils import timezone
from api.email_notifier import send_incident_email_with_captures

# Créer un incident de test
camera = Camera.objects.first()
incident = Incident.objects.create(
    camera=camera,
    incident_type='intrusion',
    description='Test email notification',
    severity='high',
    timestamp=timezone.now()
)

# Envoyer l'email
send_incident_email_with_captures(incident)
```

### Test 2 : Vérifier la Configuration SMTP

```bash
python manage.py shell
```

```python
from django.core.mail import send_mail
from django.conf import settings

# Test simple
send_mail(
    'Test SECURIVISION',
    'Ceci est un test',
    settings.EMAIL_HOST_USER,
    ['Mouhamed.Diop@emines.um6p.ma'],
    fail_silently=False
)
```

Si vous recevez l'email, la configuration est correcte.

## 🔧 Dépannage

### Problème : Aucun email reçu

**Vérifications :**

1. **Vérifier les logs Django** :
   ```bash
   python manage.py runserver
   # Chercher les messages :
   # "✅ Email envoyé avec succès"
   # ou "❌ Erreur envoi email"
   ```

2. **Vérifier la configuration SMTP** :
   - Email et mot de passe corrects
   - Serveur SMTP accessible
   - Port 587 ouvert

3. **Vérifier les paramètres système** :
   ```python
   from api.models import SystemSettings
   settings = SystemSettings.get_settings()
   print(f"Notifications activées: {settings.email_notifications_enabled}")
   print(f"Destinataires: {settings.email_recipients}")
   ```

4. **Vérifier le dossier spam** :
   - Les emails peuvent être dans le dossier spam
   - Vérifier le filtre anti-spam

### Problème : Erreur "Authentication failed"

**Solution :**
- Vérifier le mot de passe dans `settings_dev.py`
- Pour Office 365, utiliser un **mot de passe d'application** (pas le mot de passe du compte)
- Générer un mot de passe d'application dans les paramètres de sécurité Office 365

### Problème : Erreur "Connection refused"

**Solution :**
- Vérifier que le port 587 n'est pas bloqué par le firewall
- Vérifier la connexion internet
- Essayer avec un autre serveur SMTP si nécessaire

### Problème : Emails envoyés mais sans pièces jointes

**Cause :**
- Aucune capture disponible pour l'incident
- Les captures ne sont pas encore créées (délai de 5 secondes)

**Solution :**
- Attendre quelques secondes après la détection
- Vérifier que les captures sont créées :
  ```python
  from api.models import IncidentCapture
  captures = IncidentCapture.objects.filter(incident_id=123)
  print(f"Captures: {captures.count()}")
  ```

## 📊 Personnalisation

### Modifier le Format de l'Email

Éditer `api/email_notifier.py` :

```python
# Modifier le sujet
subject = f"[SECURIVISION] ALERTE - {incident.get_incident_type_display()}"

# Modifier le corps
message_lines = [
    f"🚨 ALERTE SECURITE",
    f"",
    f"Un incident a été détecté :",
    # ... votre format personnalisé
]
```

### Ajouter des Informations Supplémentaires

```python
# Ajouter des informations dans l'email
message_lines.append(f"Confiance détection: {incident.confidence:.1%}")
message_lines.append(f"Zone: {incident.camera.location}")
```

### Filtrer les Types d'Incidents

Pour n'envoyer des emails que pour certains types :

```python
# Dans intelligence_engine.py, après création de l'incident
if incident_type in ['INTRUSION_CRITIQUE', 'INTRUSION_ZONE_PRIVEE']:
    trigger_email_notification(incident.id)
```

## 🔐 Sécurité

### Mot de Passe d'Application Office 365

Pour Office 365, utilisez un **mot de passe d'application** :

1. Aller sur https://account.microsoft.com/security
2. Activer l'authentification à deux facteurs
3. Créer un mot de passe d'application
4. Utiliser ce mot de passe dans `settings_dev.py`

### Ne Pas Commiter les Mots de Passe

⚠️ **Important** : Ne jamais commiter les mots de passe dans Git !

Utiliser des variables d'environnement :

```python
# settings_dev.py
import os
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_PASSWORD', 'default_password')
```

## 📈 Statistiques

### Vérifier les Emails Envoyés

Les logs Django contiennent les informations :

```
✅ Email envoyé avec succès pour incident 123
📧 Notification email programmée pour incident 123
```

### Compter les Notifications

```python
from api.models import Incident
from django.utils import timezone
from datetime import timedelta

# Incidents des dernières 24h
recent = Incident.objects.filter(
    timestamp__gte=timezone.now() - timedelta(hours=24)
)
print(f"Incidents (24h): {recent.count()}")
# Chaque incident devrait avoir généré un email
```

## ✅ Checklist de Configuration

- [ ] Configuration SMTP dans `settings_dev.py`
- [ ] Mot de passe d'application Office 365 configuré
- [ ] Test d'envoi réussi
- [ ] Destinataires configurés
- [ ] Notifications activées dans System Settings
- [ ] Vérification des logs
- [ ] Test avec un incident réel

## 🎯 Résumé

**Fonctionnement :**
1. ✅ Incident détecté → Créé dans la base
2. ✅ Notification email programmée (thread en arrière-plan)
3. ✅ Attente de 5 secondes pour les captures
4. ✅ Email envoyé avec captures en pièces jointes
5. ✅ Logs Django confirment l'envoi

**Configuration :**
- ✅ SMTP configuré pour Office 365
- ✅ Destinataires configurables
- ✅ Envoi automatique activé par défaut

---

**Note :** Les emails sont envoyés en arrière-plan pour ne pas bloquer la création d'incidents. En cas d'erreur, les logs Django contiennent les détails.






