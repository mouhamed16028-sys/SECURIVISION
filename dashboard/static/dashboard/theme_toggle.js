/**
 * Theme Toggle - SECURIVISION
 * Basculer entre mode sombre et mode clair (white mode)
 */
class ThemeToggle {
    constructor() {
        this.theme = localStorage.getItem('theme') || 'dark';
        // Appliquer immédiatement le thème (avant DOMContentLoaded)
        this.applyThemeImmediate(this.theme);
        this.init();
    }
    
    applyThemeImmediate(theme) {
        // Appliquer le thème immédiatement, même si le DOM n'est pas prêt
        if (document.body) {
            document.documentElement.setAttribute('data-theme', theme);
            document.body.classList.remove('dark-mode', 'light-mode');
            document.body.classList.add(`${theme}-mode`);
        }
    }
    
    init() {
        // Appliquer le thème au chargement
        this.applyTheme(this.theme);
        
        // Ne pas créer automatiquement le bouton flottant
        // Le bouton sera créé manuellement dans parametres.html
    }
    
    createToggleButton(container = null) {
        // Si un conteneur est fourni, créer le bouton dedans
        // Sinon, créer un bouton flottant (pour compatibilité)
        const btn = document.createElement('button');
        btn.id = 'theme-toggle-btn';
        btn.className = 'theme-toggle-btn';
        btn.setAttribute('aria-label', 'Basculer le thème');
        btn.innerHTML = this.theme === 'dark' ? '☀️' : '🌙';
        btn.title = this.theme === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre';
        
        btn.onclick = () => this.toggle();
        
        if (container) {
            container.appendChild(btn);
        } else {
            // Bouton flottant (pour compatibilité)
            btn.style.position = 'fixed';
            btn.style.bottom = '20px';
            btn.style.right = '20px';
            document.body.appendChild(btn);
        }
        
        return btn;
    }
    
    applyTheme(theme) {
        console.log('🎨 Application du thème:', theme);
        
        // Utiliser requestAnimationFrame pour une transition fluide
        requestAnimationFrame(() => {
            document.documentElement.setAttribute('data-theme', theme);
            document.body.classList.remove('dark-mode', 'light-mode');
            document.body.classList.add(`${theme}-mode`);
            
            // Forcer le reflow pour s'assurer que les styles sont appliqués
            void document.body.offsetHeight;
            
            // Mettre à jour le bouton si il existe
            const btn = document.getElementById('theme-toggle-btn');
            if (btn) {
                btn.innerHTML = theme === 'dark' ? '☀️' : '🌙';
                btn.title = theme === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre';
            }
            
            // Mettre à jour tous les boutons inline
            const inlineBtns = document.querySelectorAll('.theme-toggle-btn-inline');
            inlineBtns.forEach(btn => {
                btn.innerHTML = theme === 'dark' ? '☀️ Passer en mode clair' : '🌙 Passer en mode sombre';
                btn.title = theme === 'dark' ? 'Passer en mode clair' : 'Passer en mode sombre';
            });
            
            // Supprimer le style de préchargement si il existe
            const preloadStyle = document.getElementById('theme-preload');
            if (preloadStyle) {
                preloadStyle.remove();
            }
            
            console.log('✅ Thème appliqué:', theme, 'Body classes:', document.body.className);
        });
    }
    
    toggle() {
        console.log('🔄 Basculement du thème depuis:', this.theme);
        this.theme = this.theme === 'dark' ? 'light' : 'dark';
        localStorage.setItem('theme', this.theme);
        console.log('🔄 Nouveau thème:', this.theme);
        this.applyTheme(this.theme);
        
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
let themeToggle;

function initThemeToggle() {
    if (!themeToggle) {
        themeToggle = new ThemeToggle();
        window.themeToggle = themeToggle;
        console.log('✅ ThemeToggle initialisé avec thème:', themeToggle.getTheme());
    }
    return themeToggle;
}

// Appliquer le thème immédiatement (avant DOMContentLoaded)
// Cette fonction est déjà appelée dans le <head> de base.html
// On la garde ici pour compatibilité avec les pages qui n'ont pas le script inline
(function() {
    const savedTheme = localStorage.getItem('theme') || 'dark';
    const html = document.documentElement;
    const body = document.body;
    
    if (html) {
        html.setAttribute('data-theme', savedTheme);
    }
    
    if (body) {
        body.classList.remove('dark-mode', 'light-mode');
        body.classList.add(`${savedTheme}-mode`);
    }
})();

// Initialiser le ThemeToggle
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initThemeToggle);
} else {
    // DOM déjà chargé
    initThemeToggle();
}

// Exposer globalement
window.ThemeToggle = ThemeToggle;

