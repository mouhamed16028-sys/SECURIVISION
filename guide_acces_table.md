# Guide d'accès à la table api_systemsettings

## Méthode 1 : Interface d'administration Django (RECOMMANDÉ)

1. Démarrer le serveur Django :
   ```
   python manage.py runserver
   ```

2. Ouvrir dans le navigateur :
   ```
   http://localhost:8000/admin/
   ```

3. Se connecter avec un compte superutilisateur

4. Aller dans "API" > "Paramètres système"

5. Cliquer sur "Paramètres système" pour modifier les valeurs

---

## Méthode 2 : Django Shell (Python)

### Lire les paramètres :
```python
python manage.py shell

# Dans le shell :
from api.models import SystemSettings
s = SystemSettings.get_settings()
print(s.email_recipients)
print(s.email_from)
print(s.email_notifications_enabled)
```

### Modifier les paramètres :
```python
from api.models import SystemSettings
s = SystemSettings.get_settings()
s.email_recipients = "nouveau@email.com"
s.email_notifications_enabled = True
s.save()
print("Paramètres mis à jour !")
```

---

## Méthode 3 : Django dbshell (SQL direct)

```bash
python manage.py dbshell
```

Puis dans SQLite :
```sql
-- Voir la structure de la table
.schema api_systemsettings

-- Lire les données
SELECT * FROM api_systemsettings;

-- Modifier les destinataires
UPDATE api_systemsettings 
SET email_recipients = 'nouveau@email.com' 
WHERE id = 1;

-- Vérifier la modification
SELECT * FROM api_systemsettings;
```

---

## Méthode 4 : DB Browser for SQLite (Outil graphique)

1. Télécharger DB Browser for SQLite : https://sqlitebrowser.org/

2. Ouvrir le fichier :
   ```
   C:\Users\DIOP\SECURIVISION\db.sqlite3
   ```

3. Aller dans l'onglet "Données" (Browse Data)

4. Sélectionner la table : `api_systemsettings`

5. Modifier directement les valeurs dans la grille

6. Cliquer sur "Écrire les changements" (Write Changes)

---

## Méthode 5 : Script Python simple

Créer un fichier `modifier_settings.py` :
```python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings_dev')
django.setup()

from api.models import SystemSettings

# Lire
s = SystemSettings.get_settings()
print(f"Destinataires: {s.email_recipients}")
print(f"Expéditeur: {s.email_from}")

# Modifier
s.email_recipients = "nouveau@email.com"
s.save()
print("Modifié !")
```

Exécuter :
```bash
python modifier_settings.py
```

---

## Emplacement du fichier de base de données

```
C:\Users\DIOP\SECURIVISION\db.sqlite3
```

---

## Structure de la table api_systemsettings

| Colonne | Type | Description |
|---------|------|-------------|
| id | INTEGER PRIMARY KEY | Identifiant (toujours 1, singleton) |
| email_notifications_enabled | BOOLEAN | Activer/désactiver notifications |
| email_recipients | TEXT | Emails séparés par des virgules |
| email_from | VARCHAR | Email expéditeur |







