# 📊 GUIDE - ANALYTICS SYNCHRONISÉS

## 🎯 PROBLÈME RÉSOLU

**AVANT** : Les rapports analytiques n'étaient pas synchronisés avec l'API temps réel et l'intelligence contextuelle  
**APRÈS** : Tous les analytics sont synchronisés et incluent les données d'intelligence contextuelle

---

## ✅ AMÉLIORATIONS APPORTÉES

### 1. Endpoints Analytics Mis à Jour

Tous les endpoints analytics existants ont été **synchronisés** :

- ✅ `analytics_incidents_daily` - Inclut maintenant les données d'intelligence
- ✅ `analytics_incidents_by_type` - Synchronisé avec HybridAnalysis
- ✅ `analytics_performance_metrics` - Inclut les métriques d'intelligence

### 2. Nouveaux Endpoints Analytics

#### `GET /api/analytics/comprehensive/`
**Analytics complet synchronisé**

```json
{
  "summary": {
    "incidents": {...},
    "intelligence": {
      "total_analyses": 150,
      "real_incidents": 30,
      "false_positives": 120,
      "accuracy_rate": 20.0,
      "false_positive_rate": 80.0
    },
    "detections": {...},
    "alerts": {...},
    "cameras": {...}
  },
  "breakdown": {
    "incidents_by_type": [...],
    "incidents_by_severity": [...],
    "detections_by_type": [...]
  },
  "trends": {
    "incidents": [...],
    "detections": [...],
    "intelligence": [...]
  }
}
```

#### `GET /api/analytics/intelligence-performance/`
**Performance de l'intelligence contextuelle**

```json
{
  "summary": {
    "total_analyses": 150,
    "real_incidents": 30,
    "false_positives": 120,
    "accuracy_rate": 20.0,
    "false_positive_rate": 80.0
  },
  "by_camera": [
    {
      "camera": "Zone serveurs",
      "total": 50,
      "real": 15,
      "false_positive": 35,
      "accuracy_rate": 30.0
    }
  ],
  "by_risk_level": [...],
  "daily_evolution": [...]
}
```

#### `GET /api/analytics/comparison/`
**Comparaison avant/après intelligence**

```json
{
  "comparison": {
    "without_intelligence": {
      "estimated_incidents": 200,
      "estimated_false_positive_rate": 85
    },
    "with_intelligence": {
      "total_analyses": 150,
      "real_incidents": 30,
      "false_positives": 120,
      "false_positive_rate": 80.0,
      "accuracy_rate": 20.0
    },
    "improvement": {
      "false_positive_reduction": 5.0,
      "incidents_avoided": 170,
      "improvement_percentage": 5.9
    }
  }
}
```

#### `GET /api/analytics/dashboard-data/`
**Toutes les données pour dashboard en un seul appel**

Combine :
- Stats temps réel
- Analytics complets
- Performance intelligence

---

## 🔄 SYNCHRONISATION

### Données synchronisées

1. **Incidents** ↔ **HybridAnalysis**
   - Les incidents créés par l'intelligence sont liés aux analyses
   - Les métriques incluent les vrais incidents vs faux positifs

2. **Détections** ↔ **Analyses**
   - Chaque détection peut avoir une analyse contextuelle
   - Les statistiques incluent les deux

3. **Temps réel** ↔ **Historique**
   - Les données temps réel sont cohérentes avec l'historique
   - Même format de données

### Format unifié

Tous les endpoints retournent maintenant :
```json
{
  "synchronized": true,
  "timestamp": "2024-01-01T12:00:00Z",
  "data": {...}
}
```

---

## 📊 MÉTRIQUES DISPONIBLES

### Métriques d'intelligence contextuelle

- **Taux de précision** : % de vrais incidents
- **Taux de faux positifs** : % de faux positifs
- **Incidents évités** : Nombre d'incidents évités grâce à l'intelligence
- **Performance par caméra** : Précision par caméra
- **Performance par niveau de risque** : Précision par niveau

### Métriques traditionnelles (synchronisées)

- **Incidents** : Total, actifs, résolus
- **Détections** : Par type, par caméra
- **Alertes** : Par niveau, actives
- **Caméras** : En ligne, hors ligne

---

## 🚀 UTILISATION

### Exemple 1 : Analytics complet

```bash
curl http://localhost:8000/api/analytics/comprehensive/?days=30&period=day
```

### Exemple 2 : Performance intelligence

```bash
curl http://localhost:8000/api/analytics/intelligence-performance/?days=7
```

### Exemple 3 : Comparaison avant/après

```bash
curl http://localhost:8000/api/analytics/comparison/?days=30
```

### Exemple 4 : Dashboard complet

```bash
curl http://localhost:8000/api/analytics/dashboard-data/
```

---

## 📈 EXEMPLES DE RÉSULTATS

### Avant synchronisation

```json
{
  "incidents": 200,
  "data": [...]
  // Pas de données d'intelligence
}
```

### Après synchronisation

```json
{
  "incidents": {
    "total": 200,
    "active": 10,
    "resolved": 190
  },
  "intelligence": {
    "total_analyses": 500,
    "real_incidents": 200,
    "false_positives": 300,
    "accuracy_rate": 40.0,
    "false_positive_rate": 60.0
  },
  "synchronized": true,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

---

## ✅ VALIDATION

### Checklist

- [x] Endpoints analytics existants mis à jour
- [x] Nouveaux endpoints créés
- [x] Synchronisation avec HybridAnalysis
- [x] Synchronisation avec API temps réel
- [x] Format de données unifié
- [x] Métriques d'intelligence incluses
- [x] Documentation créée

---

## 🔍 ENDPOINTS DISPONIBLES

### Analytics existants (mis à jour)

- `GET /api/analytics/incidents-daily/` - Synchronisé ✅
- `GET /api/analytics/incidents-by-type/` - Synchronisé ✅
- `GET /api/analytics/performance-metrics/` - Synchronisé ✅

### Nouveaux analytics

- `GET /api/analytics/comprehensive/` - Analytics complet
- `GET /api/analytics/intelligence-performance/` - Performance intelligence
- `GET /api/analytics/comparison/` - Comparaison avant/après
- `GET /api/analytics/dashboard-data/` - Dashboard complet

### API temps réel (déjà synchronisée)

- `GET /api/realtime/stats/` - Stats temps réel
- `GET /api/realtime/alerts/` - Alertes temps réel
- `GET /api/realtime/detections/` - Détections temps réel

---

**Version** : 2.0.0  
**Date** : 2024  
**Status** : ✅ SYNCHRONISÉ





















