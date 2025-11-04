/**
 * Application principale - Gestion de l'interface et de la carte Leaflet
 */

// Variables globales
let processor = new SatelliteImageProcessor();
let map = null;
let layers = {};
let layerGroups = {};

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
});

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

    // Inputs de géoréférencement
    document.getElementById('centerLat').addEventListener('change', updateGeoReference);
    document.getElementById('centerLon').addEventListener('change', updateGeoReference);
    document.getElementById('scaleKm').addEventListener('change', updateGeoReference);

    // Boutons de téléchargement
    document.querySelectorAll('.download-btn').forEach(btn => {
        btn.addEventListener('click', (e) => {
            const category = e.target.dataset.category;
            processor.downloadGeoJSON(category);
        });
    });

    // Bouton télécharger tout
    const downloadAllBtn = document.getElementById('downloadAllBtn');
    if (downloadAllBtn) {
        downloadAllBtn.addEventListener('click', () => {
            processor.downloadAllGeoJSON();
        });
    }

    // Toggles des couches
    document.querySelectorAll('.layer-toggle input[type="checkbox"]').forEach(toggle => {
        toggle.addEventListener('change', handleLayerToggle);
    });
}

/**
 * Gère l'upload de l'image
 */
async function handleImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const preview = document.getElementById('imagePreview');
    preview.innerHTML = '';
    preview.classList.remove('empty');

    try {
        // Afficher l'aperçu
        const img = await processor.loadImage(file);
        const imgElement = document.createElement('img');
        imgElement.src = img.src;
        preview.appendChild(imgElement);

        // Activer le bouton de traitement
        document.getElementById('processBtn').disabled = false;

        showStatus('Image chargée avec succès!', 'success');
    } catch (error) {
        console.error('Erreur lors du chargement de l\'image:', error);
        showStatus('Erreur lors du chargement de l\'image', 'error');
    }
}

/**
 * Met à jour les paramètres de géoréférencement
 */
function updateGeoReference() {
    const lat = parseFloat(document.getElementById('centerLat').value);
    const lon = parseFloat(document.getElementById('centerLon').value);
    const scale = parseFloat(document.getElementById('scaleKm').value);

    processor.setGeoReference(lat, lon, scale);
}

/**
 * Gère le traitement de l'image
 */
async function handleImageProcessing() {
    const processBtn = document.getElementById('processBtn');
    processBtn.disabled = true;
    processBtn.classList.add('loading');

    try {
        // Mettre à jour les paramètres de géoréférencement
        updateGeoReference();

        // Afficher le statut de traitement
        showStatus('Traitement de l\'image en cours...', 'processing');

        // Traiter l'image avec progression
        await new Promise(resolve => {
            setTimeout(() => {
                processor.processImage((progress) => {
                    showStatus(`Analyse en cours... ${progress}%`, 'processing');
                });

                // Simplifier les polygones pour de meilleures performances
                processor.simplifyPolygons();

                resolve();
            }, 100);
        });

        // Obtenir les statistiques
        const stats = processor.getStats();

        // Mettre à jour les compteurs
        updateFeatureCounts(stats);

        // Afficher les sections de résultats
        document.getElementById('resultsSection').style.display = 'block';
        document.getElementById('mapSection').style.display = 'block';

        // Initialiser ou mettre à jour la carte
        initializeMap();

        showStatus('Traitement terminé avec succès!', 'success');

        // Faire défiler vers les résultats
        document.getElementById('resultsSection').scrollIntoView({
            behavior: 'smooth',
            block: 'start'
        });

    } catch (error) {
        console.error('Erreur lors du traitement:', error);
        showStatus('Erreur lors du traitement de l\'image', 'error');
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
            countElement.textContent = `${data.featureCount} features`;

            // Activer le bouton de téléchargement
            const downloadBtn = card.querySelector('.download-btn');
            downloadBtn.disabled = data.featureCount === 0;
        }
    }
}

/**
 * Initialise la carte Leaflet
 */
function initializeMap() {
    const centerLat = parseFloat(document.getElementById('centerLat').value);
    const centerLon = parseFloat(document.getElementById('centerLon').value);

    if (!map) {
        // Créer la carte
        map = L.map('map').setView([centerLat, centerLon], 13);

        // Ajouter le fond de carte
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            attribution: '© OpenStreetMap contributors',
            maxZoom: 19
        }).addTo(map);
    } else {
        // Centrer la carte
        map.setView([centerLat, centerLon], 13);

        // Supprimer les anciennes couches
        for (const category in layerGroups) {
            if (layerGroups[category]) {
                map.removeLayer(layerGroups[category]);
            }
        }
    }

    // Ajouter les nouvelles couches
    const allGeoJSON = processor.getAllGeoJSON();
    layerGroups = {};

    for (const [category, geojson] of Object.entries(allGeoJSON)) {
        if (geojson && geojson.features && geojson.features.length > 0) {
            const layerGroup = L.geoJSON(geojson, {
                style: categoryStyles[category],
                onEachFeature: (feature, layer) => {
                    // Ajouter un popup
                    const props = feature.properties;
                    layer.bindPopup(`
                        <strong>${props.name}</strong><br>
                        Catégorie: ${category}<br>
                        ID: ${props.id}
                    `);
                }
            });

            layerGroups[category] = layerGroup;
            layerGroup.addTo(map);
        }
    }

    // Ajuster les limites de la carte pour inclure toutes les features
    const allLayers = Object.values(layerGroups);
    if (allLayers.length > 0) {
        const group = L.featureGroup(allLayers);
        map.fitBounds(group.getBounds().pad(0.1));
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

    // Masquer automatiquement les messages de succès après 3 secondes
    if (type === 'success') {
        setTimeout(() => {
            statusDiv.style.display = 'none';
        }, 3000);
    }
}

/**
 * Gestion des erreurs globales
 */
window.addEventListener('error', (event) => {
    console.error('Erreur globale:', event.error);
    showStatus('Une erreur est survenue', 'error');
});

/**
 * Gestion des erreurs de promesses non gérées
 */
window.addEventListener('unhandledrejection', (event) => {
    console.error('Promesse rejetée:', event.reason);
    showStatus('Une erreur est survenue', 'error');
});
