/**
 * Dark Mode Simple - SECURIVISION
 * Mode sombre simple et efficace pour usage local
 */
class SimpleDarkMode {
    constructor() {
        this.theme = localStorage.getItem('theme') || 'light';
        this.init();
    }
    
    init() {
        // Appliquer le thème au chargement
        document.documentElement.setAttribute('data-theme', this.theme);
        if (this.theme === 'dark') {
            document.body.classList.add('dark-mode');
        }
        
        // Créer le bouton toggle
        this.createToggleButton();
    }
    
    createToggleButton() {
        // Vérifier si le bouton existe déjà
        if (document.getElementById('darkmode-toggle')) {
            return;
        }
        
        const btn = document.createElement('button');
        btn.id = 'darkmode-toggle';
        btn.innerHTML = this.theme === 'light' ? '🌙' : '☀️';
        btn.title = 'Basculer le mode sombre';
        btn.className = 'darkmode-toggle-btn';
        btn.setAttribute('aria-label', 'Toggle dark mode');
        
        btn.onclick = () => this.toggle();
        document.body.appendChild(btn);
    }
    
    toggle() {
        this.theme = this.theme === 'light' ? 'dark' : 'light';
        localStorage.setItem('theme', this.theme);
        document.documentElement.setAttribute('data-theme', this.theme);
        document.body.classList.toggle('dark-mode');
        
        const btn = document.getElementById('darkmode-toggle');
        if (btn) {
            btn.innerHTML = this.theme === 'light' ? '🌙' : '☀️';
        }
        
        // Événement personnalisé pour les autres composants
        document.dispatchEvent(new CustomEvent('themeChanged', { 
            detail: { theme: this.theme } 
        }));
    }
    
    getTheme() {
        return this.theme;
    }
}

// Initialiser au chargement
let darkMode;
document.addEventListener('DOMContentLoaded', function() {
    darkMode = new SimpleDarkMode();
});

// Exposer globalement
window.SimpleDarkMode = SimpleDarkMode;
window.darkMode = darkMode;











