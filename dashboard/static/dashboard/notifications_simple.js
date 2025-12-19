/**
 * Notifications Simples - SECURIVISION
 * Système de notifications visuelles pour usage local
 */
class SimpleNotifications {
    static container = null;
    
    static init() {
        // Créer le conteneur de notifications
        if (!this.container) {
            this.container = document.createElement('div');
            this.container.id = 'notifications-container';
            this.container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 10000;
                display: flex;
                flex-direction: column;
                gap: 10px;
                max-width: 400px;
            `;
            document.body.appendChild(this.container);
        }
        
        // Demander la permission pour les notifications du navigateur
        if ('Notification' in window && Notification.permission === 'default') {
            Notification.requestPermission();
        }
    }
    
    static show(title, message, type = 'info', duration = 5000) {
        // Initialiser si nécessaire
        if (!this.container) {
            this.init();
        }
        
        // Créer la notification
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        
        // Icônes selon le type
        const icons = {
            'info': 'ℹ️',
            'success': '✅',
            'warning': '⚠️',
            'error': '❌',
            'alert': '🚨'
        };
        
        const icon = icons[type] || icons.info;
        
        notification.innerHTML = `
            <div class="notification-content">
                <span class="notification-icon">${icon}</span>
                <div class="notification-text">
                    <strong class="notification-title">${title}</strong>
                    <p class="notification-message">${message}</p>
                </div>
                <button class="notification-close" onclick="this.parentElement.parentElement.remove()" aria-label="Fermer">×</button>
            </div>
        `;
        
        // Styles selon le type
        const colors = {
            'info': { bg: '#2196F3', border: '#1976D2' },
            'success': { bg: '#4CAF50', border: '#388E3C' },
            'warning': { bg: '#FF9800', border: '#F57C00' },
            'error': { bg: '#F44336', border: '#D32F2F' },
            'alert': { bg: '#E91E63', border: '#C2185B' }
        };
        
        const color = colors[type] || colors.info;
        
        notification.style.cssText = `
            background: ${color.bg};
            border-left: 4px solid ${color.border};
            color: white;
            padding: 15px 20px;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
            animation: slideInRight 0.3s ease;
            cursor: pointer;
        `;
        
        // Styles internes
        const style = document.createElement('style');
        style.textContent = `
            .notification-content {
                display: flex;
                align-items: flex-start;
                gap: 12px;
            }
            .notification-icon {
                font-size: 24px;
                flex-shrink: 0;
            }
            .notification-text {
                flex: 1;
            }
            .notification-title {
                display: block;
                font-size: 14px;
                font-weight: 700;
                margin-bottom: 4px;
            }
            .notification-message {
                margin: 0;
                font-size: 13px;
                opacity: 0.95;
                line-height: 1.4;
            }
            .notification-close {
                background: rgba(255,255,255,0.2);
                border: none;
                color: white;
                width: 24px;
                height: 24px;
                border-radius: 50%;
                cursor: pointer;
                font-size: 18px;
                line-height: 1;
                flex-shrink: 0;
                transition: background 0.2s;
            }
            .notification-close:hover {
                background: rgba(255,255,255,0.3);
            }
            @keyframes slideInRight {
                from {
                    transform: translateX(100%);
                    opacity: 0;
                }
                to {
                    transform: translateX(0);
                    opacity: 1;
                }
            }
            @keyframes slideOutRight {
                from {
                    transform: translateX(0);
                    opacity: 1;
                }
                to {
                    transform: translateX(100%);
                    opacity: 0;
                }
            }
        `;
        if (!document.getElementById('notification-styles')) {
            style.id = 'notification-styles';
            document.head.appendChild(style);
        }
        
        this.container.appendChild(notification);
        
        // Notification du navigateur si permission accordée
        if ('Notification' in window && Notification.permission === 'granted') {
            try {
                new Notification(title, {
                    body: message,
                    icon: '/static/dashboard/favicon.ico',
                    tag: type
                });
            } catch (e) {
                console.debug('Notification browser non disponible:', e);
            }
        }
        
        // Auto-remove après la durée spécifiée
        setTimeout(() => {
            if (notification.parentElement) {
                notification.style.animation = 'slideOutRight 0.3s ease';
                setTimeout(() => {
                    if (notification.parentElement) {
                        notification.remove();
                    }
                }, 300);
            }
        }, duration);
        
        // Click pour fermer
        notification.addEventListener('click', (e) => {
            if (e.target !== notification.querySelector('.notification-close')) {
                notification.style.animation = 'slideOutRight 0.3s ease';
                setTimeout(() => notification.remove(), 300);
            }
        });
        
        return notification;
    }
    
    static success(title, message, duration) {
        return this.show(title, message, 'success', duration);
    }
    
    static error(title, message, duration) {
        return this.show(title, message, 'error', duration);
    }
    
    static warning(title, message, duration) {
        return this.show(title, message, 'warning', duration);
    }
    
    static alert(title, message, duration) {
        return this.show(title, message, 'alert', duration);
    }
    
    static info(title, message, duration) {
        return this.show(title, message, 'info', duration);
    }
}

// Initialiser au chargement
document.addEventListener('DOMContentLoaded', function() {
    SimpleNotifications.init();
});

// Exposer globalement
window.SimpleNotifications = SimpleNotifications;
window.showNotification = (title, message, type) => SimpleNotifications.show(title, message, type);











