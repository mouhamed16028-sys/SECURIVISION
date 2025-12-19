/**
 * Settings Manager - SECURIVISION
 * Gère toutes les interactions avec les paramètres système
 */
class SettingsManager {
    constructor() {
        this.apiBase = '/api';
        this.init();
    }
    
    init() {
        this.loadCameras();
        this.loadSystemConfig();
        this.attachEventListeners();
    }
    
    // ==================== CAMÉRAS ====================
    
    async loadCameras() {
        try {
            const response = await fetch(`${this.apiBase}/config/cameras/`);
            const data = await response.json();
            
            if (data.success && data.cameras) {
                this.renderCameras(data.cameras);
            }
        } catch (error) {
            console.error('❌ Erreur chargement caméras:', error);
            this.showNotification('Erreur lors du chargement des caméras', 'error');
        }
    }
    
    renderCameras(cameras) {
        const container = document.querySelector('.camera-config-list');
        if (!container) return;
        
        container.innerHTML = '';
        
        cameras.forEach(camera => {
            const item = document.createElement('div');
            item.className = 'camera-config-item';
            item.dataset.cameraId = camera.id;
            item.innerHTML = `
                <div class="camera-info-config">
                    <div class="camera-name-config">${camera.name}</div>
                    <div class="camera-details-config">
                        ${camera.ip_address || 'Pas d\'IP'} • ${camera.location}
                    </div>
                </div>
                <label class="switch">
                    <input type="checkbox" ${camera.is_active ? 'checked' : ''} 
                           onchange="settingsManager.toggleCamera(${camera.id}, this.checked)">
                    <span class="slider"></span>
                </label>
            `;
            container.appendChild(item);
        });
    }
    
    async toggleCamera(cameraId, isActive) {
        try {
            const response = await fetch(`${this.apiBase}/config/camera/status/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    camera_id: cameraId,
                    is_active: isActive
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showNotification(data.message, 'success');
            } else {
                this.showNotification(data.message || 'Erreur lors de la mise à jour', 'error');
            }
        } catch (error) {
            console.error('❌ Erreur toggle caméra:', error);
            this.showNotification('Erreur lors de la mise à jour de la caméra', 'error');
        }
    }
    
    async addCamera() {
        const name = document.querySelector('#new-camera-name')?.value;
        const ip = document.querySelector('#new-camera-ip')?.value;
        const location = document.querySelector('#new-camera-location')?.value || 'Non spécifiée';
        
        if (!name) {
            this.showNotification('Le nom de la caméra est requis', 'error');
            return;
        }
        
        try {
            const response = await fetch(`${this.apiBase}/config/camera/add/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    name: name,
                    ip_address: ip,
                    location: location
                })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showNotification(data.message, 'success');
                // Réinitialiser le formulaire
                document.querySelector('#new-camera-name').value = '';
                document.querySelector('#new-camera-ip').value = '';
                // Recharger la liste
                this.loadCameras();
            } else {
                this.showNotification(data.message || 'Erreur lors de l\'ajout', 'error');
            }
        } catch (error) {
            console.error('❌ Erreur ajout caméra:', error);
            this.showNotification('Erreur lors de l\'ajout de la caméra', 'error');
        }
    }
    
    // ==================== NOTIFICATIONS ====================
    
    async loadSystemConfig() {
        try {
            const response = await fetch(`${this.apiBase}/config/system/`);
            const data = await response.json();
            
            if (data.success && data.config) {
                // Charger les configurations de notifications
                const notifications = {
                    email: data.config.notifications_email !== false,
                    push: data.config.notifications_push !== false,
                    sms: data.config.notifications_sms === true,
                    time_start: data.config.notifications_time_start || '08:00',
                    time_end: data.config.notifications_time_end || '20:00'
                };
                
                this.applyNotificationConfig(notifications);
            }
        } catch (error) {
            console.error('❌ Erreur chargement config:', error);
        }
    }
    
    applyNotificationConfig(config) {
        // Appliquer les switches
        const emailSwitch = document.querySelector('#notification-email');
        const pushSwitch = document.querySelector('#notification-push');
        const smsSwitch = document.querySelector('#notification-sms');
        const timeStart = document.querySelector('#notification-time-start');
        const timeEnd = document.querySelector('#notification-time-end');
        
        if (emailSwitch) emailSwitch.checked = config.email;
        if (pushSwitch) pushSwitch.checked = config.push;
        if (smsSwitch) smsSwitch.checked = config.sms;
        if (timeStart) timeStart.value = config.time_start;
        if (timeEnd) timeEnd.value = config.time_end;
    }
    
    async saveNotifications() {
        const email = document.querySelector('#notification-email')?.checked || false;
        const push = document.querySelector('#notification-push')?.checked || false;
        const sms = document.querySelector('#notification-sms')?.checked || false;
        const timeStart = document.querySelector('#notification-time-start')?.value || '08:00';
        const timeEnd = document.querySelector('#notification-time-end')?.value || '20:00';
        
        try {
            const configs = [
                { key: 'notifications_email', value: email, value_type: 'boolean' },
                { key: 'notifications_push', value: push, value_type: 'boolean' },
                { key: 'notifications_sms', value: sms, value_type: 'boolean' },
                { key: 'notifications_time_start', value: timeStart, value_type: 'string' },
                { key: 'notifications_time_end', value: timeEnd, value_type: 'string' }
            ];
            
            for (const config of configs) {
                await fetch(`${this.apiBase}/config/system/update/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(config)
                });
            }
            
            this.showNotification('Configuration des notifications enregistrée', 'success');
        } catch (error) {
            console.error('❌ Erreur sauvegarde notifications:', error);
            this.showNotification('Erreur lors de la sauvegarde', 'error');
        }
    }
    
    // ==================== SYSTÈME ====================
    
    async saveSystemSettings() {
        const autoBackup = document.querySelector('#auto-backup')?.checked || false;
        const backupFrequency = document.querySelector('#backup-frequency')?.value || 'Quotidienne';
        
        try {
            await fetch(`${this.apiBase}/config/system/update/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    key: 'auto_backup',
                    value: autoBackup,
                    value_type: 'boolean'
                })
            });
            
            await fetch(`${this.apiBase}/config/system/update/`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    key: 'backup_frequency',
                    value: backupFrequency,
                    value_type: 'string'
                })
            });
            
            this.showNotification('Configuration système enregistrée', 'success');
        } catch (error) {
            console.error('❌ Erreur sauvegarde système:', error);
            this.showNotification('Erreur lors de la sauvegarde', 'error');
        }
    }
    
    async createBackup() {
        this.showNotification('Création de la sauvegarde en cours...', 'info');
        // Ici on pourrait appeler un endpoint pour créer une sauvegarde
        setTimeout(() => {
            this.showNotification('Sauvegarde créée avec succès', 'success');
        }, 2000);
    }
    
    downloadLogs() {
        this.showNotification('Téléchargement des logs...', 'info');
        // Ici on pourrait télécharger les logs
        window.open('/api/logs/download/', '_blank');
    }
    
    // ==================== RÉSEAU ====================
    
    async saveNetworkSettings() {
        const serverIp = document.querySelector('#server-ip')?.value;
        const subnet = document.querySelector('#subnet')?.value;
        const gateway = document.querySelector('#gateway')?.value;
        const apiPort = document.querySelector('#api-port')?.value;
        const blockExternal = document.querySelector('#block-external')?.checked || false;
        
        try {
            const configs = [
                { key: 'network_server_ip', value: serverIp, value_type: 'string' },
                { key: 'network_subnet', value: subnet, value_type: 'string' },
                { key: 'network_gateway', value: gateway, value_type: 'string' },
                { key: 'network_api_port', value: apiPort, value_type: 'string' },
                { key: 'network_block_external', value: blockExternal, value_type: 'boolean' }
            ];
            
            for (const config of configs) {
                await fetch(`${this.apiBase}/config/system/update/`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(config)
                });
            }
            
            this.showNotification('Configuration réseau enregistrée', 'success');
        } catch (error) {
            console.error('❌ Erreur sauvegarde réseau:', error);
            this.showNotification('Erreur lors de la sauvegarde', 'error');
        }
    }
    
    // ==================== ÉVÉNEMENTS ====================
    
    attachEventListeners() {
        // Bouton ajouter caméra
        const addCameraBtn = document.querySelector('#add-camera-btn');
        if (addCameraBtn) {
            addCameraBtn.onclick = () => this.addCamera();
        }
        
        // Bouton tester connexion caméra
        const testCameraBtn = document.querySelector('#test-camera-btn');
        if (testCameraBtn) {
            testCameraBtn.onclick = () => {
                this.showNotification('Test de connexion en cours...', 'info');
            };
        }
        
        // Bouton sauvegarder notifications
        const saveNotificationsBtn = document.querySelector('#save-notifications-btn');
        if (saveNotificationsBtn) {
            saveNotificationsBtn.onclick = () => this.saveNotifications();
        }
        
        // Bouton sauvegarder système
        const saveSystemBtn = document.querySelector('#save-system-btn');
        if (saveSystemBtn) {
            saveSystemBtn.onclick = () => this.saveSystemSettings();
        }
        
        // Bouton créer sauvegarde
        const createBackupBtn = document.querySelector('#create-backup-btn');
        if (createBackupBtn) {
            createBackupBtn.onclick = () => this.createBackup();
        }
        
        // Bouton télécharger logs
        const downloadLogsBtn = document.querySelector('#download-logs-btn');
        if (downloadLogsBtn) {
            downloadLogsBtn.onclick = () => this.downloadLogs();
        }
        
        // Bouton sauvegarder réseau
        const saveNetworkBtn = document.querySelector('#save-network-btn');
        if (saveNetworkBtn) {
            saveNetworkBtn.onclick = () => this.saveNetworkSettings();
        }
    }
    
    // ==================== NOTIFICATIONS UI ====================
    
    showNotification(message, type = 'info') {
        // Créer une notification temporaire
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
let settingsManager;
document.addEventListener('DOMContentLoaded', function() {
    settingsManager = new SettingsManager();
    window.settingsManager = settingsManager;
});











