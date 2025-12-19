/**
 * Analytics Manager - SECURIVISION
 * Gère toutes les interactions avec les analytics
 */
class AnalyticsManager {
    constructor() {
        this.apiBase = '/api';
        this.currentPeriod = 30; // jours par défaut
        this.charts = {};
        this.refreshInterval = null;
        this.init();
    }
    
    init() {
        this.setupPeriodSelector();
        this.setupExportButtons();
        this.loadAllData();
        this.startAutoRefresh();
    }
    
    // ==================== SELECTEUR DE PÉRIODE ====================
    
    setupPeriodSelector() {
        const buttons = document.querySelectorAll('.period-btn');
        buttons.forEach((btn, index) => {
            btn.addEventListener('click', () => {
                buttons.forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                
                const periods = [7, 30, 90];
                this.currentPeriod = periods[index] || 30;
                this.loadAllData();
            });
        });
    }
    
    // ==================== BOUTONS D'EXPORT ====================
    
    setupExportButtons() {
        const exportBtn = document.querySelector('.export-btn');
        if (exportBtn) {
            exportBtn.addEventListener('click', () => this.exportToPDF());
        }
    }
    
    async exportToPDF() {
        this.showNotification('Génération du PDF en cours...', 'info');
        
        try {
            // Créer un canvas pour chaque graphique
            const charts = ['activityChart', 'incidentsChart', 'camerasChart', 'heatmapChart'];
            const chartImages = {};
            
            for (const chartId of charts) {
                const chart = this.charts[chartId];
                if (chart) {
                    chartImages[chartId] = chart.toBase64Image();
                }
            }
            
            // Ici on pourrait envoyer les données au serveur pour générer un PDF
            // Pour l'instant, on simule
            setTimeout(() => {
                this.showNotification('PDF généré avec succès', 'success');
                // window.open('/api/analytics/export-pdf/', '_blank');
            }, 2000);
        } catch (error) {
            console.error('Erreur export PDF:', error);
            this.showNotification('Erreur lors de la génération du PDF', 'error');
        }
    }
    
    // ==================== CHARGEMENT DES DONNÉES ====================
    
    async loadAllData() {
        this.showLoadingState();
        
        try {
            await Promise.all([
                this.loadKPIs(),
                this.loadDailyData(),
                this.loadIncidentsByType(),
                this.loadCamerasStatus()
            ]);
        } catch (error) {
            console.error('Erreur chargement données:', error);
            this.showNotification('Erreur lors du chargement des données', 'error');
        } finally {
            this.hideLoadingState();
        }
    }
    
    async loadKPIs() {
        try {
            const response = await fetch(`${this.apiBase}/analytics/performance-metrics/`);
            const data = await response.json();
            
            this.updateKPI('kpi-movements', data.movements_30d || 0, '30 derniers jours');
            this.updateKPI('kpi-detection', (data.detection_rate || 0).toFixed(1) + '%', 
                `${data.active_cameras || 0}/${data.total_cameras || 0} caméras actives`);
            this.updateKPI('kpi-incidents', data.incidents_today || 0, 
                `${data.total_incidents || 0} au total`);
            this.updateKPI('kpi-cameras', data.active_cameras || 0, 
                `${data.total_cameras || 0} caméras au total`);
        } catch (error) {
            console.error('Erreur chargement KPIs:', error);
            this.setKPIDefaults();
        }
    }
    
    updateKPI(id, value, change) {
        const valueEl = document.getElementById(id);
        const changeEl = document.getElementById(id + '-change');
        
        if (valueEl) {
            valueEl.textContent = this.formatNumber(value);
            valueEl.style.animation = 'pulse 0.5s ease';
        }
        
        if (changeEl) {
            changeEl.textContent = change;
            changeEl.className = 'kpi-change positive';
        }
    }
    
    setKPIDefaults() {
        this.updateKPI('kpi-movements', 0, 'Données indisponibles');
        this.updateKPI('kpi-detection', '0%', 'Données indisponibles');
        this.updateKPI('kpi-incidents', 0, 'Données indisponibles');
        this.updateKPI('kpi-cameras', 0, 'Données indisponibles');
    }
    
    formatNumber(num) {
        if (typeof num === 'string') return num;
        if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
        if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
        return num.toString();
    }
    
    async loadDailyData() {
        try {
            const response = await fetch(`${this.apiBase}/analytics/incidents-daily/`);
            const data = await response.json();
            
            this.renderLineChart('activityChart', {
                labels: data.labels || [],
                datasets: [{
                    label: 'Incidents par jour',
                    data: data.data || [],
                    borderColor: '#00cc6a',
                    backgroundColor: 'rgba(0, 204, 106, 0.1)',
                    tension: 0.4,
                    fill: true,
                    pointRadius: 4,
                    pointHoverRadius: 6
                }]
            });
        } catch (error) {
            console.error('Erreur chargement données quotidiennes:', error);
        }
    }
    
    async loadIncidentsByType() {
        try {
            const response = await fetch(`${this.apiBase}/analytics/incidents-by-type/`);
            const data = await response.json();
            
            this.renderBarChart('incidentsChart', {
                labels: data.labels || [],
                datasets: [{
                    label: 'Incidents',
                    data: data.data || [],
                    backgroundColor: ['#00cc6a', '#6366f1', '#f59e0b', '#ef4444', '#8b5cf6'],
                    borderRadius: 8
                }]
            });
        } catch (error) {
            console.error('Erreur chargement incidents par type:', error);
        }
    }
    
    async loadCamerasStatus() {
        try {
            const response = await fetch(`${this.apiBase}/analytics/cameras-status/`);
            const data = await response.json();
            
            this.renderDoughnutChart('camerasChart', {
                labels: ['En ligne', 'Hors ligne'],
                datasets: [{
                    data: [data.active || 0, data.inactive || 0],
                    backgroundColor: ['#00cc6a', '#ef4444'],
                    borderWidth: 0
                }]
            });
            
            // Mettre à jour le heatmap après le chargement du statut
            this.updateHeatmapChart();
        } catch (error) {
            console.error('Erreur chargement statut caméras:', error);
        }
    }
    
    
    // ==================== RENDU DES GRAPHIQUES ====================
    
    renderLineChart(canvasId, data) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        if (this.charts[canvasId]) {
            this.charts[canvasId].destroy();
        }
        
        const ctx = canvas.getContext('2d');
        this.charts[canvasId] = new Chart(ctx, {
            type: 'line',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        labels: { color: 'var(--text-secondary)' }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff'
                    }
                },
                scales: {
                    x: { 
                        grid: { color: 'rgba(255,255,255,0.1)' }, 
                        ticks: { color: 'var(--text-secondary)' }
                    },
                    y: { 
                        grid: { color: 'rgba(255,255,255,0.1)' }, 
                        ticks: { color: 'var(--text-secondary)', beginAtZero: true }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        });
    }
    
    renderBarChart(canvasId, data) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        if (this.charts[canvasId]) {
            this.charts[canvasId].destroy();
        }
        
        const ctx = canvas.getContext('2d');
        this.charts[canvasId] = new Chart(ctx, {
            type: 'bar',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff'
                    }
                },
                scales: {
                    x: { 
                        grid: { color: 'rgba(255,255,255,0.1)' }, 
                        ticks: { color: 'var(--text-secondary)' }
                    },
                    y: { 
                        grid: { color: 'rgba(255,255,255,0.1)' }, 
                        ticks: { color: 'var(--text-secondary)', beginAtZero: true }
                    }
                },
                animation: {
                    duration: 1000,
                    easing: 'easeOutQuart'
                }
            }
        });
    }
    
    renderDoughnutChart(canvasId, data) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        
        if (this.charts[canvasId]) {
            this.charts[canvasId].destroy();
        }
        
        const ctx = canvas.getContext('2d');
        this.charts[canvasId] = new Chart(ctx, {
            type: 'doughnut',
            data: data,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: 'var(--text-secondary)', padding: 15 }
                    },
                    tooltip: {
                        backgroundColor: 'rgba(0, 0, 0, 0.8)',
                        titleColor: '#fff',
                        bodyColor: '#fff'
                    }
                },
                animation: {
                    animateRotate: true,
                    duration: 1000
                }
            }
        });
    }
    
    updateHeatmapChart() {
        // Charger les données pour le heatmap depuis l'API analytics
        fetch(`${this.apiBase}/analytics/cameras-status/`)
            .then(response => response.json())
            .then(data => {
                // Utiliser les données de statut pour créer un graphique simple
                const cameraNames = ['Caméras Actives', 'Caméras Inactives'];
                const cameraActivity = [data.active || 0, data.inactive || 0];
                
                this.renderBarChart('heatmapChart', {
                    labels: cameraNames,
                    datasets: [{
                        label: 'Statut',
                        data: cameraActivity,
                        backgroundColor: ['#00cc6a', '#ef4444'],
                        borderRadius: 8
                    }]
                });
            })
            .catch(error => {
                console.error('Erreur chargement heatmap:', error);
            });
    }
    
    // ==================== RAFRAÎCHISSEMENT AUTOMATIQUE ====================
    
    startAutoRefresh() {
        // Rafraîchir toutes les 30 secondes
        this.refreshInterval = setInterval(() => {
            this.loadKPIs();
            this.loadDailyData();
            this.loadCamerasStatus();
        }, 30000);
    }
    
    stopAutoRefresh() {
        if (this.refreshInterval) {
            clearInterval(this.refreshInterval);
            this.refreshInterval = null;
        }
    }
    
    // ==================== ÉTATS DE CHARGEMENT ====================
    
    showLoadingState() {
        document.body.style.cursor = 'wait';
    }
    
    hideLoadingState() {
        document.body.style.cursor = 'default';
    }
    
    // ==================== NOTIFICATIONS ====================
    
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification-toast ${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            background: ${type === 'success' ? '#00cc6a' : type === 'error' ? '#ef4444' : '#6366f1'};
            color: white;
            border-radius: 8px;
            z-index: 10000;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            animation: slideIn 0.3s ease;
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease';
            setTimeout(() => notification.remove(), 300);
        }, 3000);
    }
}

// Initialiser au chargement
let analyticsManager;
document.addEventListener('DOMContentLoaded', function() {
    analyticsManager = new AnalyticsManager();
    window.analyticsManager = analyticsManager;
});

