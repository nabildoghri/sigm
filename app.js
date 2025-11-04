/**
 * Application principale - Frontend pour l'API SIG
 * Communique avec le backend FastAPI pour le traitement des images
 */

// Configuration
const API_BASE_URL = 'http://localhost:8000';

// Variables globales
let currentSessionId = null;
let map = null;
let layerGroups = {};
let currentStats = {};

// Configuration des styles pour chaque catégorie
const categoryStyles = {
    roads: {
        color: '#333333',
        fillColor: '#555555',
        fillOpacity: 0.6,
        weight: 2
    },
    buildings: {
        color: '#8B4513',
        fillColor: '#CD853F',
        fillOpacity: 0.7,
        weight: 2
    },
    fields: {
        color: '#9ACD32',
        fillColor: '#ADFF2F',
        fillOpacity: 0.6,
        weight: 1
    },
    water: {
        color: '#0000CD',
        fillColor: '#4169E1',
        fillOpacity: 0.7,
        weight: 2
    },
    vegetation: {
        color: '#006400',
        fillColor: '#228B22',
        fillOpacity: 0.6,
        weight: 1
    },
    bare_soil: {
        color: '#D2691E',
        fillColor: '#F4A460',
        fillOpacity: 0.5,
        weight: 1
    }
};

// Initialisation au chargement de la page
document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    checkAPIHealth();
});

/**
 * Vérifie que l'API est accessible
 */
async function checkAPIHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        if (response.ok) {
            console.log('API backend accessible');
        }
    } catch (error) {
        console.error('API backend non accessible:', error);
        showStatus(
            'Erreur: Le serveur backend n\'est pas accessible. Démarrez-le avec: uvicorn backend.main:app --reload',
            'error'
        );
    }
}

/**
 * Initialise tous les écouteurs d'événements
 */
function initializeEventListeners() {
    // Upload d'image
    const imageInput = document.getElementById('imageInput');
    imageInput.addEventListener('change', handleImageUpload);

    // Bouton de traitement
    const processBtn = document.getElementById('processBtn');
    processBtn.addEventListener('click', handleImageProcessing);

    // Boutons de téléchargement
    document.querySelectorAll('.download-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const category = e.target.dataset.category;
            downloadGeoJSON(category);
        });
    });

    // Bouton télécharger tout
    const downloadAllBtn = document.getElementById('downloadAllBtn');
    if (downloadAllBtn) {
        downloadAllBtn.addEventListener('click', downloadAllGeoJSON);
    }

    // Toggles des couches
    document.querySelectorAll('.layer-toggle input[type="checkbox"]').forEach(toggle => {
        toggle.addEventListener('change', handleLayerToggle);
    });
}

/**
 * Gère l'upload de l'image vers l'API
 */
async function handleImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const preview = document.getElementById('imagePreview');
    preview.innerHTML = '';
    preview.classList.remove('empty');

    try {
        // Afficher l'aperçu local
        const reader = new FileReader();
        reader.onload = (e) => {
            const img = document.createElement('img');
            img.src = e.target.result;
            preview.appendChild(img);
        };
        reader.readAsDataURL(file);

        // Uploader vers l'API
        showStatus('Upload de l\'image en cours...', 'processing');

        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch(`${API_BASE_URL}/upload`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`Erreur HTTP: ${response.status}`);
        }

        const data = await response.json();
        currentSessionId = data.session_id;

        // Activer le bouton de traitement
        document.getElementById('processBtn').disabled = false;

        showStatus('Image uploadée avec succès!', 'success');

    } catch (error) {
        console.error('Erreur lors de l\'upload:', error);
        showStatus('Erreur lors de l\'upload de l\'image', 'error');
        document.getElementById('processBtn').disabled = true;
    }
}

/**
 * Gère le traitement de l'image via l'API
 */
async function handleImageProcessing() {
    if (!currentSessionId) {
        showStatus('Aucune image uploadée', 'error');
        return;
    }

    const processBtn = document.getElementById('processBtn');
    processBtn.disabled = true;
    processBtn.classList.add('loading');

    try {
        // Récupérer les paramètres de géoréférencement
        const centerLat = parseFloat(document.getElementById('centerLat').value);
        const centerLon = parseFloat(document.getElementById('centerLon').value);
        const scaleKm = parseFloat(document.getElementById('scaleKm').value);

        // Validation
        if (isNaN(centerLat) || isNaN(centerLon) || isNaN(scaleKm)) {
            throw new Error('Paramètres de géoréférencement invalides');
        }

        showStatus('Traitement de l\'image en cours... Cela peut prendre quelques secondes.', 'processing');

        // Envoyer la requête de traitement à l'API
        const response = await fetch(`${API_BASE_URL}/process`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                session_id: currentSessionId,
                center_lat: centerLat,
                center_lon: centerLon,
                scale_km: scaleKm,
                merge_polygons: true,
                simplify_tolerance: 0.00001
            })
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || `Erreur HTTP: ${response.status}`);
        }

        const data = await response.json();
        currentStats = data.statistics;

        // Mettre à jour les compteurs
        updateFeatureCounts(data.statistics);

        // Charger et afficher les GeoJSON
        await loadAndDisplayGeoJSON();

        // Afficher les sections de résultats
        document.getElementById('resultsSection').style.display = 'block';
        document.getElementById('mapSection').style.display = 'block';

        showStatus('Traitement terminé avec succès!', 'success');

        // Faire défiler vers les résultats
        document.getElementById('resultsSection').scrollIntoView({
            behavior: 'smooth',
            block: 'start'
        });

    } catch (error) {
        console.error('Erreur lors du traitement:', error);
        showStatus(`Erreur lors du traitement: ${error.message}`, 'error');
    } finally {
        processBtn.disabled = false;
        processBtn.classList.remove('loading');
    }
}

/**
 * Met à jour les compteurs de features
 */
function updateFeatureCounts(stats) {
    for (const [category, data] of Object.entries(stats)) {
        const card = document.querySelector(`.category-card[data-category="${category}"]`);
        if (card) {
            const countElement = card.querySelector('.feature-count');
            countElement.textContent = `${data.feature_count} features (${data.coverage_percent}% de couverture)`;

            // Activer le bouton de téléchargement
            const downloadBtn = card.querySelector('.download-btn');
            downloadBtn.disabled = data.feature_count === 0;
        }
    }
}

/**
 * Charge et affiche tous les GeoJSON sur la carte
 */
async function loadAndDisplayGeoJSON() {
    try {
        // Récupérer tous les GeoJSON
        const response = await fetch(`${API_BASE_URL}/geojson/all/${currentSessionId}`);

        if (!response.ok) {
            throw new Error(`Erreur HTTP: ${response.status}`);
        }

        const data = await response.json();
        const geojsonData = data.geojson_data;
        const params = data.processing_params;

        // Initialiser la carte si nécessaire
        if (!map) {
            map = L.map('map').setView([params.center_lat, params.center_lon], 13);

            L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                attribution: '© OpenStreetMap contributors',
                maxZoom: 19
            }).addTo(map);
        } else {
            // Supprimer les anciennes couches
            for (const category in layerGroups) {
                if (layerGroups[category]) {
                    map.removeLayer(layerGroups[category]);
                }
            }
        }

        // Ajouter les nouvelles couches
        layerGroups = {};
        const allLayers = [];

        for (const [category, geojson] of Object.entries(geojsonData)) {
            if (geojson && geojson.features && geojson.features.length > 0) {
                const layerGroup = L.geoJSON(geojson, {
                    style: categoryStyles[category],
                    onEachFeature: (feature, layer) => {
                        // Ajouter un popup
                        const props = feature.properties;
                        layer.bindPopup(`
                            <strong>${props.name}</strong><br>
                            Catégorie: ${category}<br>
                            ID: ${props.id}<br>
                            Aire: ${props.area_deg2} deg²
                        `);
                    }
                });

                layerGroups[category] = layerGroup;
                layerGroup.addTo(map);
                allLayers.push(layerGroup);
            }
        }

        // Ajuster les limites de la carte
        if (allLayers.length > 0) {
            const group = L.featureGroup(allLayers);
            map.fitBounds(group.getBounds().pad(0.1));
        }

    } catch (error) {
        console.error('Erreur lors du chargement des GeoJSON:', error);
        showStatus('Erreur lors du chargement des données cartographiques', 'error');
    }
}

/**
 * Télécharge un fichier GeoJSON spécifique
 */
async function downloadGeoJSON(category) {
    if (!currentSessionId) return;

    try {
        const url = `${API_BASE_URL}/geojson/download/${currentSessionId}/${category}`;
        window.open(url, '_blank');
    } catch (error) {
        console.error('Erreur lors du téléchargement:', error);
        showStatus('Erreur lors du téléchargement', 'error');
    }
}

/**
 * Télécharge tous les fichiers GeoJSON
 */
async function downloadAllGeoJSON() {
    if (!currentSessionId) return;

    const categories = Object.keys(categoryStyles);

    for (const category of categories) {
        if (currentStats[category] && currentStats[category].feature_count > 0) {
            await downloadGeoJSON(category);
            // Petit délai entre chaque téléchargement
            await new Promise(resolve => setTimeout(resolve, 300));
        }
    }
}

/**
 * Gère le toggle des couches
 */
function handleLayerToggle(event) {
    const checkbox = event.target;
    const category = checkbox.id.replace('toggle-', '');

    if (layerGroups[category]) {
        if (checkbox.checked) {
            layerGroups[category].addTo(map);
        } else {
            map.removeLayer(layerGroups[category]);
        }
    }
}

/**
 * Affiche un message de statut
 */
function showStatus(message, type) {
    const statusDiv = document.getElementById('processingStatus');
    statusDiv.textContent = message;
    statusDiv.className = 'processing-status active ' + type;
    statusDiv.style.display = 'block';

    // Masquer automatiquement les messages de succès après 5 secondes
    if (type === 'success') {
        setTimeout(() => {
            statusDiv.style.display = 'none';
        }, 5000);
    }
}

/**
 * Gestion des erreurs globales
 */
window.addEventListener('error', (event) => {
    console.error('Erreur globale:', event.error);
});

window.addEventListener('unhandledrejection', (event) => {
    console.error('Promesse rejetée:', event.reason);
});
