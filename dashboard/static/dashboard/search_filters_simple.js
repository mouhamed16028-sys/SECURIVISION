/**
 * Recherche et Filtres Simples - SECURIVISION
 * Système de recherche et filtrage pour les incidents
 */
class SimpleSearchFilters {
    constructor() {
        this.searchInput = null;
        this.filterType = null;
        this.filterDate = null;
        this.filterStatus = null;
        this.init();
    }
    
    init() {
        // Créer les éléments de recherche/filtres s'ils n'existent pas
        this.createSearchBar();
        
        // Attacher les événements
        this.attachEvents();
    }
    
    createSearchBar() {
        // Vérifier si la barre de recherche existe déjà
        if (document.getElementById('simple-search-container')) {
            return;
        }
        
        // Créer le conteneur
        const container = document.createElement('div');
        container.id = 'simple-search-container';
        container.className = 'simple-search-container';
        container.innerHTML = `
            <div class="search-filters-bar">
                <input type="text" 
                       id="search-input" 
                       class="search-input"
                       placeholder="🔍 Rechercher incidents..." 
                       autocomplete="off">
                
                <select id="filter-type" class="filter-select">
                    <option value="all">Tous les types</option>
                    <option value="intrusion">Intrusions</option>
                    <option value="motion">Mouvements</option>
                    <option value="suspicious">Suspects</option>
                </select>
                
                <select id="filter-status" class="filter-select">
                    <option value="all">Tous les statuts</option>
                    <option value="detected">Détectés</option>
                    <option value="resolved">Résolus</option>
                    <option value="false_positive">Faux positifs</option>
                </select>
                
                <input type="date" 
                       id="filter-date" 
                       class="filter-date"
                       title="Filtrer par date">
                
                <button id="clear-filters" class="clear-filters-btn" title="Réinitialiser les filtres">
                    ✕ Effacer
                </button>
            </div>
        `;
        
        // Insérer avant le contenu principal ou dans un conteneur spécifique
        const mainContent = document.querySelector('.main-content') || 
                           document.querySelector('.content') || 
                           document.querySelector('main') ||
                           document.body;
        
        if (mainContent) {
            mainContent.insertBefore(container, mainContent.firstChild);
        }
        
        // Styles
        const style = document.createElement('style');
        style.id = 'search-filters-styles';
        style.textContent = `
            .simple-search-container {
                margin-bottom: 20px;
                padding: 15px;
                background: var(--bg-secondary, rgba(26, 26, 26, 0.8));
                border-radius: 12px;
                border: 1px solid var(--border-color, rgba(255, 255, 255, 0.1));
            }
            
            .search-filters-bar {
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
                align-items: center;
            }
            
            .search-input {
                flex: 1;
                min-width: 200px;
                padding: 10px 15px;
                border: 1px solid var(--border-color, rgba(255, 255, 255, 0.1));
                border-radius: 8px;
                background: var(--bg-tertiary, rgba(255, 255, 255, 0.05));
                color: var(--text-primary, #ffffff);
                font-size: 14px;
            }
            
            .search-input:focus {
                outline: none;
                border-color: var(--primary, #00cc6a);
                box-shadow: 0 0 0 3px rgba(0, 204, 106, 0.1);
            }
            
            .filter-select,
            .filter-date {
                padding: 10px 15px;
                border: 1px solid var(--border-color, rgba(255, 255, 255, 0.1));
                border-radius: 8px;
                background: var(--bg-tertiary, rgba(255, 255, 255, 0.05));
                color: var(--text-primary, #ffffff);
                font-size: 14px;
                cursor: pointer;
            }
            
            .filter-select:focus,
            .filter-date:focus {
                outline: none;
                border-color: var(--primary, #00cc6a);
            }
            
            .clear-filters-btn {
                padding: 10px 20px;
                background: rgba(239, 68, 68, 0.2);
                border: 1px solid rgba(239, 68, 68, 0.3);
                border-radius: 8px;
                color: #ef4444;
                font-size: 14px;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.2s;
            }
            
            .clear-filters-btn:hover {
                background: rgba(239, 68, 68, 0.3);
                transform: translateY(-1px);
            }
            
            .incident-card.hidden {
                display: none !important;
            }
            
            .no-results {
                text-align: center;
                padding: 40px;
                color: var(--text-secondary, #888888);
                font-size: 16px;
            }
        `;
        
        if (!document.getElementById('search-filters-styles')) {
            document.head.appendChild(style);
        }
    }
    
    attachEvents() {
        this.searchInput = document.getElementById('search-input');
        this.filterType = document.getElementById('filter-type');
        this.filterDate = document.getElementById('filter-date');
        this.filterStatus = document.getElementById('filter-status');
        const clearBtn = document.getElementById('clear-filters');
        
        if (this.searchInput) {
            this.searchInput.addEventListener('input', () => this.filter());
        }
        
        if (this.filterType) {
            this.filterType.addEventListener('change', () => this.filter());
        }
        
        if (this.filterDate) {
            this.filterDate.addEventListener('change', () => this.filter());
        }
        
        if (this.filterStatus) {
            this.filterStatus.addEventListener('change', () => this.filter());
        }
        
        if (clearBtn) {
            clearBtn.addEventListener('click', () => this.clearFilters());
        }
    }
    
    filter() {
        const search = (this.searchInput?.value || '').toLowerCase();
        const type = this.filterType?.value || 'all';
        const date = this.filterDate?.value || '';
        const status = this.filterStatus?.value || 'all';
        
        // Sélectionner tous les éléments d'incidents
        // S'adapter selon la structure HTML de votre dashboard
        const incidentCards = document.querySelectorAll('.incident-card, .incident-item, [data-incident-id]');
        
        let visibleCount = 0;
        
        incidentCards.forEach(card => {
            const text = card.textContent.toLowerCase();
            const cardType = card.dataset.type || card.getAttribute('data-type') || '';
            const cardDate = card.dataset.date || card.getAttribute('data-date') || '';
            const cardStatus = card.dataset.status || card.getAttribute('data-status') || '';
            
            // Vérifier les critères
            const matchesSearch = !search || text.includes(search);
            const matchesType = type === 'all' || cardType.toLowerCase() === type.toLowerCase();
            const matchesDate = !date || cardDate === date;
            const matchesStatus = status === 'all' || cardStatus.toLowerCase() === status.toLowerCase();
            
            if (matchesSearch && matchesType && matchesDate && matchesStatus) {
                card.classList.remove('hidden');
                visibleCount++;
            } else {
                card.classList.add('hidden');
            }
        });
        
        // Afficher un message si aucun résultat
        this.showNoResults(visibleCount === 0 && (search || type !== 'all' || date || status !== 'all'));
    }
    
    showNoResults(show) {
        let noResults = document.getElementById('no-results-message');
        
        if (show && !noResults) {
            noResults = document.createElement('div');
            noResults.id = 'no-results-message';
            noResults.className = 'no-results';
            noResults.textContent = '🔍 Aucun incident ne correspond à vos critères de recherche';
            
            const container = document.querySelector('.incidents-list') || 
                             document.querySelector('.main-content') ||
                             document.body;
            if (container) {
                container.appendChild(noResults);
            }
        } else if (!show && noResults) {
            noResults.remove();
        }
    }
    
    clearFilters() {
        if (this.searchInput) this.searchInput.value = '';
        if (this.filterType) this.filterType.value = 'all';
        if (this.filterDate) this.filterDate.value = '';
        if (this.filterStatus) this.filterStatus.value = 'all';
        this.filter();
    }
}

// Initialiser au chargement
document.addEventListener('DOMContentLoaded', function() {
    window.simpleSearchFilters = new SimpleSearchFilters();
});

// Exposer globalement
window.SimpleSearchFilters = SimpleSearchFilters;











