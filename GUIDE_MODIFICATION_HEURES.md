# Guide : Modification des Plages Horaires

## 📍 Où modifier les plages horaires ?

Il y a **3 méthodes** pour modifier les plages horaires :

---

## 🎯 Méthode 1 : Script Python (Recommandé)

### Script interactif
```bash
python scripts/update_zone_hours.py
```

Ce script vous permet de modifier :
- **Zone Principale** : Heures critiques (par défaut: 22h-6h)
- **Zone Privée** : Heures d'accès autorisées (par défaut: 8h-18h)

### Script direct (sans interaction)
Modifiez directement les valeurs dans `scripts/update_zone_hours.py` ou créez votre propre script :

```python
from api.models import SystemConfig

# Zone Principale (heures critiques)
SystemConfig.set_config('private_zone_main_hours_start', 20, 'integer', 'Heure de début zone principale')
SystemConfig.set_config('private_zone_main_hours_end', 6, 'integer', 'Heure de fin zone principale')

# Zone Privée (heures d'accès autorisées)
SystemConfig.set_config('private_zone_hours_start', 8, 'integer', 'Heure de début zone privée')
SystemConfig.set_config('private_zone_hours_end', 18, 'integer', 'Heure de fin zone privée')
```

---

## 🎯 Méthode 2 : Via le Dashboard (Si disponible)

1. Allez sur le dashboard : `http://localhost:8000/dashboard/`
2. Accédez à la page **Paramètres** (`/dashboard/parametres/`)
3. Cherchez la section **Plages horaires** ou **Configuration des zones**
4. Modifiez les heures et sauvegardez

> **Note** : Cette interface peut ne pas être encore implémentée. Dans ce cas, utilisez la méthode 1.

---

## 🎯 Méthode 3 : Directement dans la base de données

### Via le shell Django
```bash
python manage.py shell
```

```python
from api.models import SystemConfig

# Zone Principale
SystemConfig.set_config('private_zone_main_hours_start', 20, 'integer')
SystemConfig.set_config('private_zone_main_hours_end', 6, 'integer')

# Zone Privée
SystemConfig.set_config('private_zone_hours_start', 8, 'integer')
SystemConfig.set_config('private_zone_hours_end', 18, 'integer')
```

---

## 📋 Clés de configuration

| Clé | Description | Valeur par défaut |
|-----|-------------|-------------------|
| `private_zone_main_hours_start` | Heure de début zone principale (heures critiques) | 22h |
| `private_zone_main_hours_end` | Heure de fin zone principale (heures critiques) | 6h |
| `private_zone_hours_start` | Heure de début zone privée (heures autorisées) | 8h |
| `private_zone_hours_end` | Heure de fin zone privée (heures autorisées) | 18h |

---

## 🔍 Vérifier la configuration actuelle

### Script simple
```bash
python scripts/show_zone_hours.py
```

### Commande Python directe
```python
from api.models import SystemConfig

main_start = SystemConfig.get_config('private_zone_main_hours_start', 22)
main_end = SystemConfig.get_config('private_zone_main_hours_end', 6)
private_start = SystemConfig.get_config('private_zone_hours_start', 8)
private_end = SystemConfig.get_config('private_zone_hours_end', 18)

print(f"Zone Principale: {main_start}h-{main_end}h")
print(f"Zone Privée: {private_start}h-{private_end}h")
```

---

## ⚙️ Comportement

### Zone Principale
- **Heures critiques** : Entre `start` et `end` (ex: 20h-6h)
- **Comportement** : Les incidents sont créés pendant ces heures si une personne est détectée
- **Exemple** : Si configuré à 20h-6h, les incidents sont créés de 20h à 6h du matin

### Zone Privée
- **Heures autorisées** : Entre `start` et `end` (ex: 8h-18h)
- **Comportement** : Accès autorisé pendant ces heures si la personne est reconnue
- **Exemple** : Si configuré à 8h-18h, accès autorisé de 8h à 18h

---

## ⚠️ Important

- Les heures sont rechargées **dynamiquement** depuis `SystemConfig`
- **Pas besoin de redémarrer le serveur** - les changements sont pris en compte immédiatement
- Les heures doivent être entre **0 et 23**
- Pour les plages qui dépassent minuit (ex: 22h-6h), le système gère automatiquement

---

## 📝 Exemples

### Exemple 1 : Zone principale 20h-6h
```python
SystemConfig.set_config('private_zone_main_hours_start', 20, 'integer')
SystemConfig.set_config('private_zone_main_hours_end', 6, 'integer')
```
→ Incidents créés de 20h à 6h du matin

### Exemple 2 : Zone privée 7h-19h
```python
SystemConfig.set_config('private_zone_hours_start', 7, 'integer')
SystemConfig.set_config('private_zone_hours_end', 19, 'integer')
```
→ Accès autorisé de 7h à 19h

### Exemple 3 : Zone principale 18h-8h (plage longue)
```python
SystemConfig.set_config('private_zone_main_hours_start', 18, 'integer')
SystemConfig.set_config('private_zone_main_hours_end', 8, 'integer')
```
→ Incidents créés de 18h à 8h du matin (14 heures)

---

## 🛠️ Scripts disponibles

- `scripts/update_zone_hours.py` - Script interactif pour modifier les heures
- `scripts/show_zone_hours.py` - Afficher la configuration actuelle
- `scripts/update_main_zone_hours.py` - Script pour modifier uniquement la zone principale
- `scripts/test_main_zone_hours.py` - Script de test pour vérifier les heures

---

## 🔧 Dépannage

### Problème : Les heures ne changent pas
**Solution** : Vérifiez que vous utilisez les bonnes clés :
- Zone principale : `private_zone_main_hours_start` et `private_zone_main_hours_end`
- Zone privée : `private_zone_hours_start` et `private_zone_hours_end`

### Problème : Erreur lors de la modification
**Solution** : Assurez-vous que les heures sont des nombres entiers entre 0 et 23

### Problème : Les changements ne sont pas pris en compte
**Solution** : Les heures sont rechargées dynamiquement, mais si le problème persiste, vérifiez les logs du serveur

---

## 📚 Fichiers de code concernés

- `backend/intelligence_engine.py` - Logique de détection des heures critiques
- `api/models.py` - Modèle SystemConfig
- `scripts/update_zone_hours.py` - Script de modification
- `scripts/show_zone_hours.py` - Script d'affichage

---

## 💡 Astuces

1. **Test rapide** : Utilisez `scripts/show_zone_hours.py` pour vérifier rapidement la configuration
2. **Modification rapide** : Créez un script Python simple avec les valeurs que vous voulez
3. **Plages qui dépassent minuit** : Le système gère automatiquement (ex: 22h-6h fonctionne correctement)

---

## 📞 Support

Si vous rencontrez des problèmes :
1. Vérifiez les logs du serveur Django
2. Utilisez `scripts/show_zone_hours.py` pour vérifier la configuration
3. Testez avec `scripts/test_main_zone_hours.py` pour valider le comportement







