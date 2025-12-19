# Guide Rapide : Enregistrement Facial + Alertes Email

## 🚀 Démarrage Rapide

### 1. Enregistrer Votre Visage (2 minutes)

```bash
python scripts/register_my_face.py
```

**Instructions :**
- Placez-vous face à la webcam
- Appuyez sur **'s'** 8-10 fois (en bougeant légèrement)
- Appuyez sur **'q'** pour terminer

✅ **Résultat :** Votre visage est enregistré et vous serez reconnu dans la zone privée.

---

### 2. Configurer les Alertes Email (1 minute)

Les emails sont **déjà configurés** et envoyés automatiquement à :
- **Destinataire par défaut** : `Mouhamed.Diop@emines.um6p.ma`

**Pour ajouter d'autres destinataires :**

Modifier `api/email_notifier.py` ligne 30 :
```python
recipients = [
    'Mouhamed.Diop@emines.um6p.ma',
    'autre@email.com',  # Ajouter ici
]
```

✅ **Résultat :** Vous recevrez un email à chaque incident détecté.

---

## 📧 Format des Emails

**Sujet :**
```
[SECURIVISION] Incident #123 - Intrusion détectée
```

**Contenu :**
- ID de l'incident
- Caméra et localisation
- Heure de détection
- Type et sévérité
- Description
- **Captures en pièces jointes** (images JPEG)

---

## ✅ Vérification

### Vérifier l'Enregistrement Facial

```bash
python tests/test_my_face_recognition.py
```

### Tester l'Envoi d'Email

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
    description='Test email',
    severity='high',
    timestamp=timezone.now()
)

# Envoyer l'email
send_incident_email_with_captures(incident)
```

Si vous recevez l'email, tout fonctionne ! ✅

---

## 📚 Guides Complets

- **Enregistrement Facial** : `GUIDE_ENREGISTREMENT_FACIAL.md`
- **Alertes Email** : `GUIDE_ALERTES_EMAIL.md`

---

## 🎯 Résumé

1. ✅ **Enregistrement** : `python scripts/register_my_face.py`
2. ✅ **Emails** : Déjà configurés, envoyés automatiquement
3. ✅ **Test** : Vérifier avec les commandes ci-dessus

**C'est tout !** Le système est prêt. 🎉






