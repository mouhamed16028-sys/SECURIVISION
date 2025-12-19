/**
 * Composant pour afficher et gérer les captures d'incidents
 */
class IncidentCapturesComponent {
    constructor(incidentId, containerId) {
        this.incidentId = incidentId;
        this.containerId = containerId;
        this.captures = [];
        this.currentCaptureIndex = 0;
    }
    
    async loadCaptures() {
        try {
            const response = await fetch(`/api/incidents/${this.incidentId}/captures/`);
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || `Erreur API: ${response.status}`);
            }
            
            const data = await response.json();
            this.captures = data.captures || [];
            
            if (this.captures.length === 0) {
                this.renderEmpty();
            } else {
                this.render();
            }
        } catch (error) {
            console.error('ERREUR chargement captures:', error);
            this.renderError(`Erreur: ${error.message}`);
        }
    }
    
    renderEmpty() {
        const container = document.getElementById(this.containerId);
        if (!container) return;
        
        container.innerHTML = `
            <div class="captures-container">
                <h3 style="display: flex; align-items: center; gap: 8px;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <rect x="5" y="6" width="14" height="12" rx="2"></rect>
                        <path d="M9 14V18H15V14"></path>
                    </svg>
                    Captures de l'incident (preuve de détection)
                </h3>
                <div class="no-captures">
                    <p style="display: flex; align-items: center; gap: 8px;">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <circle cx="12" cy="12" r="10"></circle>
                            <line x1="12" y1="8" x2="12" y2="12"></line>
                            <line x1="12" y1="16" x2="12.01" y2="16"></line>
                        </svg>
                        Aucune capture disponible pour cet incident
                    </p>
                    <p style="color: var(--text-secondary); font-size: 13px; margin-top: 10px;">
                        Les captures sont créées automatiquement lors de la détection YOLO.<br>
                        Si aucune capture n'est présente, cela peut indiquer un problème technique.
                    </p>
                    <button class="btn-retry" onclick="retryCaptures(${this.incidentId})" style="margin-top: 15px; display: flex; align-items: center; gap: 8px; justify-content: center;">
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <polyline points="23 4 23 10 17 10"></polyline>
                            <polyline points="1 20 1 14 7 14"></polyline>
                            <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                        </svg>
                        Actualiser
                    </button>
                </div>
            </div>
        `;
    }

    render() {
        const container = document.getElementById(this.containerId);
        if (!container) return;
        
        container.innerHTML = `
            <div class="captures-container">
                <div class="captures-header">
                    <h3 style="display: flex; align-items: center; gap: 8px;">
                        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <rect x="5" y="6" width="14" height="12" rx="2"></rect>
                            <path d="M9 14V18H15V14"></path>
                        </svg>
                        Captures de preuve (${this.captures.length} images)
                    </h3>
                    <div class="capture-actions">
                        <button class="btn-download-all" onclick="downloadAllCaptures(${this.incidentId})" style="display: flex; align-items: center; gap: 8px; justify-content: center;">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                                <polyline points="7 10 12 15 17 10"></polyline>
                                <line x1="12" y1="15" x2="12" y2="3"></line>
                            </svg>
                            Télécharger toutes
                        </button>
                    </div>
                </div>
                
                <div class="captures-grid">
                    ${this.captures.map((capture, index) => `
                        <div class="capture-card" onclick="openCaptureDetail(${capture.id}, ${index})">
                            <div class="capture-thumbnail-wrapper">
                                <img src="${capture.thumbnail_url || `/api/captures/${capture.id}/thumbnail/`}" 
                                     alt="Capture ${capture.sequence_number}"
                                     class="capture-thumbnail"
                                     loading="lazy"
                                     onerror="this.src='/static/no-image.jpg'; this.onerror=null;">
                                ${capture.has_detections ? 
                                    `<span class="detection-badge" style="display: flex; align-items: center; gap: 4px;">
                                        <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                            <circle cx="12" cy="12" r="10"></circle>
                                            <circle cx="12" cy="12" r="6"></circle>
                                            <circle cx="12" cy="12" r="2"></circle>
                                        </svg>
                                        ${capture.detection_count || 0}
                                    </span>` : ''}
                                <span class="sequence-badge">#${capture.sequence_number}</span>
                            </div>
                            <div class="capture-info">
                                <span class="capture-time">${this.formatTime(capture.timestamp)}</span>
                                ${capture.has_detections ? 
                                    `<span class="detection-info">${capture.detection_count || 0} détection(s)</span>` : 
                                    '<span class="no-detection">Aucune détection</span>'}
                            </div>
                            <button class="btn-view-capture" onclick="event.stopPropagation(); viewCapture(${capture.id})" style="display: flex; align-items: center; gap: 6px; justify-content: center;">
                                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                                    <circle cx="12" cy="12" r="3"></circle>
                                </svg>
                                Voir
                            </button>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }
    
    renderError(message) {
        const container = document.getElementById(this.containerId);
        if (container) {
            container.innerHTML = `
                <div class="captures-container">
                    <div class="capture-error">
                        <p style="display: flex; align-items: center; gap: 8px;">
                            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <circle cx="12" cy="12" r="10"></circle>
                                <line x1="12" y1="8" x2="12" y2="12"></line>
                                <line x1="12" y1="16" x2="12.01" y2="16"></line>
                            </svg>
                            ${message}
                        </p>
                        <p>Vérifie la connexion API</p>
                        <button class="btn-retry" onclick="location.reload()" style="display: flex; align-items: center; gap: 8px; justify-content: center;">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <polyline points="23 4 23 10 17 10"></polyline>
                                <polyline points="1 20 1 14 7 14"></polyline>
                                <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                            </svg>
                            Recharger
                        </button>
                        <button class="btn-retry" onclick="retryCaptures(${this.incidentId})" style="display: flex; align-items: center; gap: 8px; justify-content: center;">
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                                <polyline points="23 4 23 10 17 10"></polyline>
                                <polyline points="1 20 1 14 7 14"></polyline>
                                <path d="M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15"></path>
                            </svg>
                            Réessayer
                        </button>
                    </div>
                </div>
            `;
        }
    }
    
    formatTime(timestamp) {
        const date = new Date(timestamp);
        return date.toLocaleString('fr-FR', {
            day: '2-digit',
            month: '2-digit',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit'
        });
    }
}

// Fonction globale pour ouvrir une capture en détail
function openCaptureDetail(captureId, index) {
    // Créer un modal pour afficher la capture en grand
    const modal = document.createElement('div');
    modal.className = 'capture-modal';
    modal.innerHTML = `
        <div class="modal-overlay" onclick="closeCaptureModal()"></div>
        <div class="modal-content">
            <div class="modal-header">
                <h3>Capture #${index + 1}</h3>
                <button class="modal-close" onclick="closeCaptureModal()" aria-label="Fermer">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
            <div class="modal-body">
                <img id="capture-full-image" src="/api/captures/${captureId}/image/" 
                     alt="Capture complète" class="capture-full">
                <div id="capture-detections" class="capture-detections"></div>
            </div>
        </div>
    `;
    
    document.body.appendChild(modal);
    
    // Charger les détections
    loadCaptureDetections(captureId);
}

// Charger les détections d'une capture
async function loadCaptureDetections(captureId) {
    try {
        const response = await fetch(`/api/incidents/${getCurrentIncidentId()}/captures/`);
        const data = await response.json();
        const capture = data.captures.find(c => c.id === captureId);
        
        if (capture && capture.detections) {
            const detectionsDiv = document.getElementById('capture-detections');
            if (detectionsDiv) {
                if (capture.detections.length > 0) {
                    detectionsDiv.innerHTML = `
                        <h4>Détections YOLO (${capture.detections.length})</h4>
                        <div class="detections-list">
                            ${capture.detections.map(det => `
                                <div class="detection-item">
                                    <span class="detection-type">${det.type}</span>
                                    <span class="detection-confidence">${(det.confidence * 100).toFixed(1)}%</span>
                                </div>
                            `).join('')}
                        </div>
                    `;
                } else {
                    detectionsDiv.innerHTML = '<p>Aucune détection sur cette capture</p>';
                }
            }
        }
    } catch (error) {
        console.error('Erreur chargement détections:', error);
    }
}

// Fermer le modal
function closeCaptureModal() {
    const modal = document.querySelector('.capture-modal');
    if (modal) {
        modal.remove();
    }
}

// Déclencher une capture pour un incident
async function triggerCaptureForIncident(incidentId) {
    try {
        const button = event.target;
        button.disabled = true;
        button.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display: inline-block; margin-right: 6px; vertical-align: middle;"><circle cx="12" cy="12" r="10"></circle><path d="M12 6v6l4 2"></path></svg> Capture en cours...';
        
        const response = await fetch(`/api/incidents/${incidentId}/capture/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                num_captures: 5,
                interval_seconds: 0.5
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            alert(`${data.captures_created} capture(s) créée(s) avec succès !`);
            // Recharger les captures
            if (window.capturesComponent) {
                window.capturesComponent.loadCaptures();
            }
        } else {
            alert(`Erreur: ${data.error || 'Impossible de créer les captures'}`);
        }
    } catch (error) {
        console.error('Erreur déclenchement capture:', error);
        alert('Erreur lors de la capture');
    } finally {
        if (button) {
            button.disabled = false;
            button.innerHTML = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display: inline-block; margin-right: 6px; vertical-align: middle;"><rect x="5" y="6" width="14" height="12" rx="2"></rect><path d="M9 14V18H15V14"></path></svg> Capturer maintenant';
        }
    }
}

// Télécharger toutes les captures d'un incident
async function downloadAllCaptures(incidentId) {
    try {
        const response = await fetch(`/api/incidents/${incidentId}/captures/`);
        const data = await response.json();
        
        if (!data.captures || data.captures.length === 0) {
            alert('Aucune capture à télécharger');
            return;
        }
        
        // Télécharger chaque capture
        for (const capture of data.captures) {
            const imgResponse = await fetch(capture.image_url);
            const blob = await imgResponse.blob();
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = `incident_${incidentId}_capture_${capture.sequence_number}.jpg`;
            document.body.appendChild(a);
            a.click();
            document.body.removeChild(a);
            window.URL.revokeObjectURL(url);
            
            // Petit délai entre les téléchargements
            await new Promise(resolve => setTimeout(resolve, 200));
        }
        
        alert(`${data.captures.length} capture(s) téléchargée(s)`);
    } catch (error) {
        console.error('Erreur téléchargement:', error);
        alert('Erreur lors du téléchargement');
    }
}

// Fonction helper pour obtenir l'ID de l'incident actuel
function getCurrentIncidentId() {
    // Essayer de récupérer depuis l'URL ou le contexte
    const urlMatch = window.location.pathname.match(/incidents\/(\d+)/);
    if (urlMatch) {
        return urlMatch[1];
    }
    // Ou depuis un attribut data
    const container = document.querySelector('[data-incident-id]');
    if (container) {
        return container.getAttribute('data-incident-id');
    }
    return null;
}

// Fonction pour réessayer le chargement des captures
function retryCaptures(incidentId) {
    if (window.capturesComponent && window.capturesComponent.incidentId === incidentId) {
        window.capturesComponent.loadCaptures();
    } else {
        // Créer un nouveau composant
        const container = document.getElementById('captures-container') || document.querySelector('.captures-container');
        if (container) {
            window.capturesComponent = new IncidentCapturesComponent(incidentId, container.id || 'captures-container');
            window.capturesComponent.loadCaptures();
        }
    }
}

// Fonction pour voir une capture
function viewCapture(captureId) {
    openCaptureDetail(captureId, 0);
}








