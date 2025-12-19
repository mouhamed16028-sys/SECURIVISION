# Guide de Tests Personnels - Mouhamed DIOP

## 🎯 Objectif

Ce guide vous permet de tester le système de reconnaissance faciale SECURIVISION avec **VOTRE visage** avant la mise en production.

## 📋 Étapes de Test

### Étape 1 : Enregistrer Votre Visage

```bash
python scripts/register_my_face.py
```

**Ce que fait ce script :**
- Crée votre profil dans la base de données (Mouhamed DIOP)
- Capture 8 échantillons de votre visage via webcam
- Enregistre les encodages faciaux
- Vérifie que l'enregistrement a fonctionné

**Instructions pendant la capture :**
1. Placez-vous face à la webcam
2. Bougez légèrement (gauche, droite, haut, bas)
3. Appuyez sur **'s'** pour capturer chaque échantillon
4. Appuyez sur **'q'** pour terminer

**Résultat attendu :**
```
✅ Profil: Mouhamed DIOP (ID: X)
✅ Échantillon 1/8 capturé (conf: 0.95)
...
✅ SUCCÈS: Vous êtes reconnu comme 'Mouhamed DIOP'
📊 Score de reconnaissance: 0.852
```

---

### Étape 2 : Tester la Reconnaissance

```bash
python tests/test_my_face_recognition.py
```

**Ce que fait ce script :**
- Vérifie que votre profil existe
- Teste la reconnaissance sous différentes conditions :
  - Visage frontal (optimal)
  - Visage de côté (30-45°)
  - Faible luminosité
  - Avec lunettes (si applicable)
  - Visage partiellement caché

**Instructions pendant les tests :**
- Suivez les instructions à l'écran
- Appuyez sur **ENTRER** quand prêt pour chaque test
- Appuyez sur **'q'** pour annuler un test

**Résultat attendu :**
```
✅ Tests réussis: 5/5
✅ Test 1: Reconnu: True, Confiance: 0.852
✅ Test 2: Reconnu: True, Confiance: 0.743
...
🎉 Excellente reconnaissance! Prêt pour la production.
```

---

### Étape 3 : Tester le Dashboard

```bash
python tests/test_dashboard_with_my_data.py
```

**Ce que fait ce script :**
- Crée des incidents de test avec votre visage
- Simule une détection en temps réel
- Vérifie l'affichage des données
- Teste le pipeline complet

**Résultat attendu :**
```
✅ Tests réussis: 4/4
✅ Création incidents: 2 incidents créés
✅ Détection temps réel: Reconnaissance: True, Score: 0.852
✅ Affichage données: 1 personnes, 8 encodages, 2 caméras
✅ Pipeline complet: Pipeline fonctionnel, incident créé
🎉 Dashboard prêt pour utilisation!
```

---

### Étape 4 : Test Complet InsightFace (Optionnel)

```bash
python tests/test_insightface_comprehensive.py
```

**Ce que fait ce script :**
- Teste l'initialisation InsightFace
- Teste la détection de visages
- Teste la génération d'embeddings
- Teste le calcul de similarité
- Teste les performances
- Teste l'intégration Django

**Résultat attendu :**
```
✅ Test 1: Initialisation - PASSED
✅ Test 2: Détection Visages - PASSED
✅ Test 3: Génération Embeddings - PASSED
✅ Test 4: Calcul Similarité - PASSED
✅ Test 5: Performances - PASSED
✅ Test 6: Intégration Django - PASSED
🎉 TOUS LES TESTS RÉUSSIS !
```

---

## 🔍 Vérification du Dashboard

Après avoir exécuté les tests, vérifiez le dashboard :

1. **Accédez au dashboard :**
   ```
   http://localhost:8000/dashboard/
   ```

2. **Vérifiez les sections :**
   - ✅ Incidents récents (devrait afficher vos incidents de test)
   - ✅ Personnes autorisées (devrait afficher "Mouhamed DIOP")
   - ✅ Statut des caméras
   - ✅ Graphiques et statistiques

3. **Testez une détection en direct :**
   - Activez une caméra zone privée
   - Placez-vous devant la caméra
   - Vérifiez que vous êtes reconnu

---

## ⚠️ Dépannage

### Problème : "Service InsightFace non disponible"

**Solution :**
```bash
python scripts/setup_face_recognition.py
```

### Problème : "Profil non trouvé"

**Solution :**
```bash
python scripts/register_my_face.py
```

### Problème : "Reconnaissance faible (< 0.6)"

**Solutions :**
1. Réenregistrez votre visage avec plus de variété d'angles
2. Améliorez l'éclairage
3. Vérifiez la qualité de la webcam
4. Ajustez le seuil dans `backend/intelligence_engine.py`

### Problème : "Webcam non disponible"

**Solutions :**
1. Vérifiez que la webcam est connectée
2. Fermez les autres applications utilisant la webcam
3. Testez avec une autre webcam si disponible

---

## 📊 Critères de Succès

Le système est prêt pour la production si :

- ✅ **Enregistrement** : Au moins 5 échantillons capturés avec succès
- ✅ **Reconnaissance** : Au moins 4/5 tests réussis avec confiance > 0.6
- ✅ **Dashboard** : Tous les tests passent
- ✅ **Performance** : Détection < 200ms, Similarité < 5ms

---

## 🎯 Prochaines Étapes

Une fois tous les tests réussis :

1. ✅ Enregistrez d'autres personnes autorisées
2. ✅ Configurez les notifications
3. ✅ Testez les scénarios réels
4. ✅ Déployez en production

---

## 📞 Support

En cas de problème :
1. Vérifiez les logs : `logs/securivision.log`
2. Consultez la documentation : `RECONNAISSANCE_FACIALE.md`
3. Vérifiez les rapports de test : `tests/report_*.json`

---

**Bon test ! 🚀**






