# 🛰️ SIGM - Système d'Information Géomatique

Application web professionnelle pour l'analyse d'images satellites et la génération de fichiers GeoJSON catégorisés.

## 🎯 Architecture

Cette application utilise une architecture moderne **client-serveur** :

- **Backend** : FastAPI (Python) avec traitement d'image professionnel
- **Frontend** : HTML5/CSS3/JavaScript avec Leaflet pour la cartographie
- **Traitement** : OpenCV, scikit-image, scikit-learn
- **Géospatial** : Shapely, Fiona, Rasterio

## 📋 Fonctionnalités

### Traitement d'images satellites
- Upload d'images via API REST
- Segmentation automatique avancée avec algorithmes de vision par ordinateur
- Classification en 6 catégories :
  - 🛣️ **Routes** : Détection de structures linéaires grises
  - 🏢 **Bâtiments** : Identification de formes rectangulaires
  - 🌾 **Champs** : Zones agricoles cultivées
  - 🌊 **Cours d'eau** : Détection de masses d'eau
  - 🌳 **Végétation** : Analyse avec NDVI approximé
  - 🏜️ **Sol nu** : Zones sans couverture

### Algorithmes de traitement
- **Prétraitement** : Filtre gaussien, égalisation CLAHE
- **Segmentation** :
  - Analyse HSV pour classification par couleur
  - Détection de contours avec Canny
  - Morphologie mathématique pour nettoyage
  - Approximation de NDVI pour la végétation
- **Post-traitement** :
  - Fusion de polygones proches
  - Simplification avec Douglas-Peucker
  - Résolution de conflits par priorité

### Génération GeoJSON
- Géoréférencement précis WGS84
- Conversion pixel → coordonnées géographiques
- Métadonnées complètes par feature
- Validation des géométries
- Export optimisé pour performances web

### Visualisation
- Carte interactive Leaflet
- Couches activables/désactivables
- Popups informatifs
- Styles différenciés par catégorie
- Zoom automatique sur l'emprise

## 🚀 Installation

### Prérequis
- Python 3.8 ou supérieur
- pip (gestionnaire de paquets Python)
- Navigateur web moderne

### Installation automatique (Linux/Mac)

```bash
# Rendre le script exécutable
chmod +x START.sh

# Lancer l'application
./START.sh
```

Le script va automatiquement :
1. Créer un environnement virtuel Python
2. Installer toutes les dépendances
3. Créer les dossiers nécessaires
4. Démarrer le serveur backend

### Installation manuelle

```bash
# 1. Créer un environnement virtuel
python3 -m venv venv

# 2. Activer l'environnement virtuel
# Linux/Mac:
source venv/bin/activate
# Windows:
venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Créer les dossiers nécessaires
mkdir -p uploads output

# 5. Démarrer le serveur backend
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## 📖 Utilisation

### 1. Démarrer l'application

Une fois le backend démarré, ouvrez `index.html` dans votre navigateur.

L'API est accessible sur :
- **API** : http://localhost:8000
- **Documentation interactive** : http://localhost:8000/docs
- **Documentation alternative** : http://localhost:8000/redoc

### 2. Traiter une image satellite

1. **Upload** : Sélectionnez une image satellite
2. **Géoréférencement** : Configurez les paramètres :
   - Latitude du centre (ex: 48.8566 pour Paris)
   - Longitude du centre (ex: 2.3522)
   - Échelle en kilomètres (ex: 1)
3. **Analyse** : Cliquez sur "Analyser l'Image"
4. **Résultats** : Consultez les statistiques par catégorie
5. **Export** : Téléchargez les fichiers GeoJSON
6. **Visualisation** : Explorez les données sur la carte Leaflet

### 3. Contrôles des couches

Utilisez les cases à cocher pour :
- ✅ Afficher une catégorie
- ❌ Masquer une catégorie
- 🎨 Combiner plusieurs couches

## 🔧 Architecture technique

### Backend (FastAPI)

```
backend/
├── main.py                 # API FastAPI, endpoints, gestion des sessions
├── image_processor.py      # Traitement d'image et segmentation
├── geojson_generator.py    # Génération de fichiers GeoJSON
└── __init__.py
```

**Endpoints principaux :**

| Méthode | Endpoint | Description |
|---------|----------|-------------|
| POST | `/upload` | Upload d'une image |
| POST | `/process` | Traitement et segmentation |
| GET | `/statistics/{session_id}` | Statistiques de traitement |
| GET | `/geojson/{session_id}/{category}` | Récupérer un GeoJSON |
| GET | `/geojson/download/{session_id}/{category}` | Télécharger un GeoJSON |
| GET | `/geojson/all/{session_id}` | Tous les GeoJSON |
| DELETE | `/session/{session_id}` | Supprimer une session |

### Frontend

```
/
├── index.html              # Interface utilisateur
├── styles.css              # Design responsive
└── app.js                  # Communication avec l'API
```

### Dépendances Python

**API & Web :**
- `fastapi` : Framework web moderne et rapide
- `uvicorn` : Serveur ASGI performant
- `python-multipart` : Support upload de fichiers

**Traitement d'image :**
- `opencv-python` : Vision par ordinateur
- `opencv-contrib-python` : Algorithmes additionnels
- `scikit-image` : Traitement d'image scientifique
- `scikit-learn` : Machine learning (clustering)
- `Pillow` : Manipulation d'images

**Calcul scientifique :**
- `numpy` : Calcul numérique
- `scipy` : Algorithmes scientifiques

**Géospatial :**
- `shapely` : Manipulation de géométries
- `fiona` : Lecture/écriture de fichiers géospatiaux
- `rasterio` : Traitement de rasters
- `pyproj` : Projections cartographiques

## 🎨 Algorithmes de segmentation

### Eau (Water)
```python
- Masque HSV sur les teintes bleues (90-130°)
- Deux plages : eau claire et eau sombre
- Morphologie : closing + opening
- Élimination des petits objets (<100 px)
```

### Végétation (Vegetation)
```python
- NDVI approximé : (Green - Red) / (Green + Red)
- Seuillage adaptatif avec Otsu
- Masque HSV sur teintes vertes (35-85°)
- Intersection des deux masques
```

### Routes (Roads)
```python
- Détection de contours Canny
- Masque HSV sur faible saturation
- Dilatation avec kernels linéaires
- Morphologie directionnelle (horizontal/vertical)
```

### Bâtiments (Buildings)
```python
- Détection de contours
- Approximation polygonale
- Filtrage par forme (4+ côtés)
- Ratio aspect 0.2-5.0
- Masque couleur (zones claires)
```

### Champs (Fields)
```python
- Masque HSV jaune/brun (15-35°)
- Masque vert clair (35-75°, saturation faible)
- Union des deux masques
- Morphologie : large closing
- Élimination petits objets (<500 px)
```

### Sol nu (Bare Soil)
```python
- Masque HSV brun/beige (10-25°)
- Saturation moyenne (20-150)
- Morphologie : closing
- Élimination petits objets (<300 px)
```

## 📊 Format GeoJSON

Structure des fichiers générés :

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "properties": {
        "id": 0,
        "category": "water",
        "name": "Cours d'eau",
        "area_deg2": 0.00012345,
        "perimeter_deg": 0.045678,
        "timestamp": "2025-11-04T..."
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [[[lon, lat], ...]]
      }
    }
  ],
  "metadata": {
    "category": "water",
    "category_name": "Cours d'eau",
    "feature_count": 42,
    "center_lat": 48.8566,
    "center_lon": 2.3522,
    "scale_km": 1,
    "image_width": 1024,
    "image_height": 768,
    "generated_at": "2025-11-04T...",
    "crs": {
      "type": "name",
      "properties": {
        "name": "EPSG:4326"
      }
    }
  }
}
```

## 🎯 Cas d'usage

- **Urbanisme** : Cartographie automatisée des zones urbaines
- **Agriculture** : Analyse des parcelles et types de cultures
- **Environnement** : Monitoring de la végétation et des ressources en eau
- **Aménagement** : Planification territoriale
- **Recherche** : Télédétection et études géospatiales
- **Enseignement** : Pédagogie SIG et traitement d'image

## 🔮 Améliorations futures

- [ ] Support des images multispectrales (bandes NIR, SWIR)
- [ ] Intégration de modèles Deep Learning (U-Net, SegNet)
- [ ] Calcul d'indices spectraux (NDVI, NDWI, NDBI)
- [ ] Export vers formats additionnels (Shapefile, KML, GeoPackage)
- [ ] Traitement par tuiles pour grandes images
- [ ] API de statistiques avancées
- [ ] Comparaison multi-temporelle
- [ ] Détection de changements
- [ ] Interface d'annotation manuelle
- [ ] Intégration avec Sentinel Hub / Google Earth Engine

## 📝 Notes techniques

### Performances
- Traitement optimisé avec NumPy
- Simplification automatique des polygones
- Limitation intelligente du nombre de features
- Fusion de polygones proches pour réduire la complexité

### Géoréférencement
```python
# Conversion pixel → géographique
lat = center_lat - (pixel_y * scale_km / 111)
lon = center_lon + (pixel_x * scale_km / (111 * cos(center_lat)))
```

### Compatibilité
- Python 3.8+
- Navigateurs : Chrome, Firefox, Safari, Edge (dernières versions)
- OS : Linux, macOS, Windows

### Limitations actuelles
- Classification basée sur la couleur (pas de ML avancé dans cette version)
- Géoréférencement manuel requis
- Pas de support des projections personnalisées
- Traitement synchrone (peut être lent pour grandes images)

## 🛠️ Développement

### Lancer en mode développement

```bash
# Backend avec rechargement automatique
cd backend
uvicorn main:app --reload --log-level debug

# Frontend : ouvrir index.html dans le navigateur
```

### Tests

```bash
# Installer pytest
pip install pytest pytest-asyncio httpx

# Lancer les tests (à venir)
pytest tests/
```

### Structure du projet

```
sigm/
├── backend/
│   ├── __init__.py
│   ├── main.py                 # API FastAPI
│   ├── image_processor.py      # Traitement d'image
│   └── geojson_generator.py    # Génération GeoJSON
├── uploads/                     # Images uploadées (généré)
├── output/                      # GeoJSON générés (généré)
├── index.html                   # Interface web
├── styles.css                   # Styles CSS
├── app.js                       # Frontend JavaScript
├── requirements.txt             # Dépendances Python
├── START.sh                     # Script de démarrage
├── .gitignore                   # Fichiers à ignorer
└── README.md                    # Cette documentation
```

## 🤝 Contribution

Les contributions sont les bienvenues !

1. Fork le projet
2. Créez une branche (`git checkout -b feature/amelioration`)
3. Committez vos changements (`git commit -m 'Ajout fonctionnalité'`)
4. Pushez vers la branche (`git push origin feature/amelioration`)
5. Ouvrez une Pull Request

## 📄 Licence

Ce projet est open source et disponible pour usage éducatif et professionnel.

## 👨‍💻 Auteur

Développé avec expertise en géomatique, télédétection et développement web.

## 🙏 Remerciements

- [FastAPI](https://fastapi.tiangolo.com/) - Framework web moderne
- [OpenCV](https://opencv.org/) - Vision par ordinateur
- [scikit-image](https://scikit-image.org/) - Traitement d'image
- [Shapely](https://shapely.readthedocs.io/) - Géométries
- [Leaflet](https://leafletjs.com/) - Cartographie interactive
- [OpenStreetMap](https://www.openstreetmap.org/) - Données cartographiques

---

**Pour démarrer :** `./START.sh` puis ouvrir `index.html`

**Documentation API :** http://localhost:8000/docs

**Support :** Créer une issue sur GitHub
