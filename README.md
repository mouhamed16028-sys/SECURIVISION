# SecuriVision

Application de détection intelligente avec YOLOv et chatbot amélioré.

## Fonctionnalités

- **Détection YOLOv filtrée** : Détecte uniquement les personnes et objets pertinents pour la sécurité
- **Chatbot interactif** : Interface conversationnelle améliorée avec gestion d'état
- **Filtrage intelligent** : Filtre les classes non pertinentes automatiquement
- **Priorisation** : Classes prioritaires (personnes, véhicules, objets dangereux) avec seuils adaptés

## Installation

```bash
pip install -r requirements.txt
```

## Utilisation

### Mode interactif

```bash
python main.py --mode interactive
```

### Analyse d'image

```bash
python main.py --mode image --image path/to/image.jpg --output result.jpg
```

## Commandes du chatbot

- `analyser` ou `détecter` : Démarrer une analyse
- `filtre [classe]` : Filtrer par classe (ex: `filtre person`)
- `paramètres` : Voir/modifier les paramètres
- `aide` : Afficher l'aide
- `quitter` : Sortir de l'application

## Classes détectées

Le système détecte automatiquement :
- Personnes
- Véhicules (voitures, motos, bus, camions)
- Objets de sécurité (couteaux, ciseaux)
- Objets courants (sacs, valises, téléphones, etc.)

Les classes non pertinentes sont automatiquement filtrées.
























