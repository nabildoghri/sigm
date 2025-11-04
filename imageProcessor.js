/**
 * Image Processor - Traitement d'images satellites et génération de GeoJSON
 * Analyse les images satellites pour extraire différentes catégories d'objets
 */

class SatelliteImageProcessor {
    constructor() {
        this.imageData = null;
        this.canvas = document.createElement('canvas');
        this.ctx = this.canvas.getContext('2d');
        this.geojsonData = {};
        this.centerLat = 48.8566; // Paris par défaut
        this.centerLon = 2.3522;
        this.scaleKm = 1;
    }

    /**
     * Charge et analyse une image
     */
    async loadImage(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = (e) => {
                const img = new Image();
                img.onload = () => {
                    this.canvas.width = img.width;
                    this.canvas.height = img.height;
                    this.ctx.drawImage(img, 0, 0);
                    this.imageData = this.ctx.getImageData(0, 0, img.width, img.height);
                    resolve(img);
                };
                img.onerror = reject;
                img.src = e.target.result;
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    }

    /**
     * Définit les paramètres de géoréférencement
     */
    setGeoReference(lat, lon, scale) {
        this.centerLat = lat;
        this.centerLon = lon;
        this.scaleKm = scale;
    }

    /**
     * Convertit les coordonnées pixel en coordonnées géographiques
     */
    pixelToGeo(x, y) {
        const width = this.imageData.width;
        const height = this.imageData.height;

        // Normaliser les coordonnées (-0.5 à 0.5)
        const normX = (x / width) - 0.5;
        const normY = (y / height) - 0.5;

        // Convertir en degrés (approximation simple)
        // 1 degré de latitude ≈ 111 km
        // 1 degré de longitude varie avec la latitude
        const kmPerDegreeLat = 111;
        const kmPerDegreeLon = 111 * Math.cos(this.centerLat * Math.PI / 180);

        const lat = this.centerLat - (normY * this.scaleKm / kmPerDegreeLat);
        const lon = this.centerLon + (normX * this.scaleKm / kmPerDegreeLon);

        return [lon, lat];
    }

    /**
     * Analyse un pixel et retourne sa catégorie
     */
    classifyPixel(r, g, b) {
        // Convertir en HSV pour une meilleure classification
        const hsv = this.rgbToHsv(r, g, b);
        const h = hsv.h;
        const s = hsv.s;
        const v = hsv.v;

        // Classification basée sur les couleurs
        // Eau - bleu
        if (h >= 180 && h <= 240 && s > 0.3 && v > 0.2) {
            return 'water';
        }

        // Végétation - vert
        if (h >= 80 && h <= 160 && s > 0.2 && v > 0.2) {
            return 'vegetation';
        }

        // Routes/asphalte - gris foncé
        if (s < 0.2 && v < 0.4) {
            return 'roads';
        }

        // Bâtiments - gris clair, blanc
        if (s < 0.2 && v >= 0.4 && v < 0.8) {
            return 'buildings';
        }

        // Champs cultivés - jaune/brun
        if ((h >= 30 && h <= 80) || (h >= 0 && h <= 30)) {
            return 'fields';
        }

        // Sol nu - brun/beige
        if (h >= 15 && h <= 45 && s > 0.2 && s < 0.6) {
            return 'bare_soil';
        }

        // Par défaut : sol nu
        return 'bare_soil';
    }

    /**
     * Convertit RGB en HSV
     */
    rgbToHsv(r, g, b) {
        r /= 255;
        g /= 255;
        b /= 255;

        const max = Math.max(r, g, b);
        const min = Math.min(r, g, b);
        const delta = max - min;

        let h = 0;
        let s = max === 0 ? 0 : delta / max;
        let v = max;

        if (delta !== 0) {
            if (max === r) {
                h = 60 * (((g - b) / delta) % 6);
            } else if (max === g) {
                h = 60 * (((b - r) / delta) + 2);
            } else {
                h = 60 * (((r - g) / delta) + 4);
            }
        }

        if (h < 0) h += 360;

        return { h, s, v };
    }

    /**
     * Traite l'image et génère les GeoJSON
     */
    processImage(progressCallback) {
        if (!this.imageData) {
            throw new Error("Aucune image chargée");
        }

        const width = this.imageData.width;
        const height = this.imageData.height;
        const data = this.imageData.data;

        // Initialiser les catégories
        const categories = {
            roads: [],
            buildings: [],
            fields: [],
            water: [],
            vegetation: [],
            bare_soil: []
        };

        // Grille de segmentation pour réduire le nombre de features
        const gridSize = Math.max(10, Math.floor(Math.min(width, height) / 50));

        // Analyser l'image par grille
        for (let y = 0; y < height; y += gridSize) {
            for (let x = 0; x < width; x += gridSize) {
                const idx = (y * width + x) * 4;
                const r = data[idx];
                const g = data[idx + 1];
                const b = data[idx + 2];
                const a = data[idx + 3];

                // Ignorer les pixels transparents
                if (a < 128) continue;

                const category = this.classifyPixel(r, g, b);

                // Créer un polygone pour cette zone
                const polygon = this.createGridPolygon(x, y, gridSize);
                categories[category].push(polygon);
            }

            // Mettre à jour la progression
            if (progressCallback && y % (gridSize * 5) === 0) {
                progressCallback(Math.floor((y / height) * 100));
            }
        }

        // Générer les GeoJSON
        this.geojsonData = {};
        for (const [category, polygons] of Object.entries(categories)) {
            this.geojsonData[category] = this.createGeoJSON(category, polygons);
        }

        if (progressCallback) {
            progressCallback(100);
        }

        return this.geojsonData;
    }

    /**
     * Crée un polygone pour une cellule de grille
     */
    createGridPolygon(x, y, size) {
        const topLeft = this.pixelToGeo(x, y);
        const topRight = this.pixelToGeo(x + size, y);
        const bottomRight = this.pixelToGeo(x + size, y + size);
        const bottomLeft = this.pixelToGeo(x, y + size);

        return [
            [topLeft, topRight, bottomRight, bottomLeft, topLeft]
        ];
    }

    /**
     * Crée un GeoJSON pour une catégorie
     */
    createGeoJSON(category, polygons) {
        const features = polygons.map((coords, idx) => ({
            type: "Feature",
            properties: {
                id: idx,
                category: category,
                name: this.getCategoryName(category),
                timestamp: new Date().toISOString()
            },
            geometry: {
                type: "Polygon",
                coordinates: coords
            }
        }));

        return {
            type: "FeatureCollection",
            features: features,
            metadata: {
                category: category,
                featureCount: features.length,
                centerLat: this.centerLat,
                centerLon: this.centerLon,
                scaleKm: this.scaleKm,
                generatedAt: new Date().toISOString()
            }
        };
    }

    /**
     * Obtient le nom français de la catégorie
     */
    getCategoryName(category) {
        const names = {
            roads: "Route",
            buildings: "Bâtiment",
            fields: "Champ",
            water: "Cours d'eau",
            vegetation: "Végétation",
            bare_soil: "Sol nu"
        };
        return names[category] || category;
    }

    /**
     * Obtient les données GeoJSON pour une catégorie
     */
    getGeoJSON(category) {
        return this.geojsonData[category] || null;
    }

    /**
     * Obtient toutes les données GeoJSON
     */
    getAllGeoJSON() {
        return this.geojsonData;
    }

    /**
     * Télécharge un fichier GeoJSON
     */
    downloadGeoJSON(category) {
        const geojson = this.getGeoJSON(category);
        if (!geojson) return;

        const blob = new Blob([JSON.stringify(geojson, null, 2)], {
            type: 'application/json'
        });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${category}_${Date.now()}.geojson`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    }

    /**
     * Télécharge tous les fichiers GeoJSON
     */
    downloadAllGeoJSON() {
        for (const category in this.geojsonData) {
            setTimeout(() => this.downloadGeoJSON(category), 200);
        }
    }

    /**
     * Obtient les statistiques
     */
    getStats() {
        const stats = {};
        for (const [category, geojson] of Object.entries(this.geojsonData)) {
            stats[category] = {
                featureCount: geojson.features.length,
                name: this.getCategoryName(category)
            };
        }
        return stats;
    }

    /**
     * Simplifie les polygones pour réduire la taille (optionnel)
     */
    simplifyPolygons(tolerance = 0.0001) {
        // Implémentation simple : garder 1 polygone sur N
        // Pour une vraie application, utiliser Douglas-Peucker ou Visvalingam
        for (const category in this.geojsonData) {
            const features = this.geojsonData[category].features;
            // Garder maximum 500 features par catégorie
            if (features.length > 500) {
                const step = Math.ceil(features.length / 500);
                this.geojsonData[category].features = features.filter((f, i) => i % step === 0);
                this.geojsonData[category].metadata.featureCount = this.geojsonData[category].features.length;
            }
        }
    }
}
