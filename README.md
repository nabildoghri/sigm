# 🛰️ SIGM - Système d'Information Géomatique

Application web complète pour l'analyse d'images satellites et la génération de fichiers GeoJSON catégorisés.

## 📋 Description

Cette application permet de :
- **Télécharger** une image satellite
- **Analyser** automatiquement l'image pour détecter différents types d'objets
- **Générer** des fichiers GeoJSON séparés pour chaque catégorie :
  - 🛣️ Routes
  - 🏢 Bâtiments
  - 🌾 Champs
  - 🌊 Cours d'eau
  - 🌳 Végétation
  - 🏜️ Sol nu
- **Visualiser** les résultats sur une carte interactive Leaflet
- **Contrôler** l'affichage de chaque couche indépendamment
- **Télécharger** les fichiers GeoJSON générés

## 🚀 Démarrage rapide

### Méthode 1 : Ouverture directe
1. Ouvrez simplement le fichier `index.html` dans votre navigateur web moderne
2. Aucune installation ou serveur requis !

### Méthode 2 : Serveur local (recommandé)
```bash
# Avec Python 3
python -m http.server 8000

# Avec Python 2
python -m SimpleHTTPServer 8000

# Avec Node.js
npx http-server -p 8000
```

Puis ouvrez http://localhost:8000 dans votre navigateur.

## 📖 Utilisation

### 1. Télécharger une image satellite

- Cliquez sur le champ de sélection de fichier
- Choisissez une image satellite (formats supportés : JPG, PNG, etc.)
- L'aperçu de l'image s'affiche automatiquement

### 2. Configurer le géoréférencement

Avant le traitement, configurez les paramètres de localisation :

- **Latitude Centre** : Latitude du centre de l'image (par défaut : Paris, 48.8566)
- **Longitude Centre** : Longitude du centre de l'image (par défaut : Paris, 2.3522)
- **Échelle** : Échelle de l'image en kilomètres (par défaut : 1 km)

Ces paramètres permettent de convertir les coordonnées pixel en coordonnées géographiques.

### 3. Analyser l'image

- Cliquez sur le bouton "🔍 Analyser l'Image"
- Le traitement commence avec affichage de la progression
- L'analyse peut prendre quelques secondes selon la taille de l'image

### 4. Consulter les résultats

Une fois le traitement terminé :

- **Cartes de catégories** : Visualisez le nombre de features détectées pour chaque catégorie
- **Téléchargements individuels** : Téléchargez le GeoJSON d'une catégorie spécifique
- **Téléchargement global** : Téléchargez tous les fichiers GeoJSON en une fois

### 5. Visualisation sur carte

La carte Leaflet affiche tous les objets détectés avec :

- **Différentes couleurs** par catégorie
- **Popups informatifs** au clic sur chaque objet
- **Contrôles de couches** pour activer/désactiver chaque catégorie
- **Zoom et navigation** interactifs

#### Contrôles des couches
Utilisez les cases à cocher pour :
- ✅ Afficher une couche
- ❌ Masquer une couche
- Combiner plusieurs couches selon vos besoins

## 🎨 Légende des couleurs

| Catégorie | Couleur | Description |
|-----------|---------|-------------|
| 🛣️ Routes | Gris foncé | Routes, chemins, asphalte |
| 🏢 Bâtiments | Brun | Structures bâties |
| 🌾 Champs | Jaune-vert | Zones agricoles cultivées |
| 🌊 Cours d'eau | Bleu | Rivières, lacs, plans d'eau |
| 🌳 Végétation | Vert | Forêts, parcs, zones végétalisées |
| 🏜️ Sol nu | Beige-brun | Zones sans couverture végétale |

## 🔬 Technologie de traitement

### Analyse d'image
L'application utilise :
- **Canvas API** pour l'analyse pixel par pixel
- **Segmentation par couleur** en espace HSV (Teinte, Saturation, Valeur)
- **Classification automatique** basée sur des seuils colorimétriques
- **Optimisation par grille** pour réduire le nombre de polygones

### Algorithme de classification

```javascript
// Conversion RGB → HSV
// Classification basée sur :
- Teinte (H) : Type d'objet (bleu=eau, vert=végétation, etc.)
- Saturation (S) : Pureté de la couleur
- Valeur (V) : Luminosité
```

### Géoréférencement

Les coordonnées pixel sont converties en coordonnées géographiques (WGS84) :

```
lat = centerLat - (pixelY * scale / 111km)
lon = centerLon + (pixelX * scale / (111km * cos(centerLat)))
```

## 📦 Structure des fichiers

```
sigm/
├── index.html              # Interface utilisateur principale
├── styles.css              # Styles et design responsif
├── app.js                  # Logique de l'application et carte Leaflet
├── imageProcessor.js       # Traitement d'image et génération GeoJSON
└── README.md              # Documentation
```

## 🔧 Technologies utilisées

- **HTML5** : Structure de l'application
- **CSS3** : Design moderne et responsif
- **JavaScript (ES6+)** : Logique applicative
- **Leaflet 1.9.4** : Cartographie interactive
- **Canvas API** : Traitement d'image
- **GeoJSON** : Format de données géospatiales

## 📊 Format GeoJSON généré

Chaque fichier GeoJSON contient :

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
    "featureCount": 42,
    "centerLat": 48.8566,
    "centerLon": 2.3522,
    "scaleKm": 1,
    "generatedAt": "2025-11-04T..."
  }
}
```

## 🎯 Cas d'usage

- **Urbanisme** : Cartographie des zones urbaines
- **Agriculture** : Analyse des parcelles agricoles
- **Environnement** : Suivi de la végétation et des cours d'eau
- **Aménagement du territoire** : Planification et développement
- **Recherche** : Études géospatiales et télédétection
- **Éducation** : Apprentissage du SIG et de la géomatique

## 🔮 Améliorations futures possibles

- [ ] Intégration de TensorFlow.js pour une segmentation IA avancée
- [ ] Support de modèles pré-entraînés (U-Net, SegNet, etc.)
- [ ] Export en formats supplémentaires (Shapefile, KML, etc.)
- [ ] Outils de dessin manuel pour corrections
- [ ] Historique des traitements
- [ ] Comparaison d'images multi-temporelles
- [ ] Calcul de statistiques avancées (surfaces, densités, etc.)
- [ ] Support des images multi-spectrales (NIR, SWIR, etc.)
- [ ] Intégration avec des API de données satellites (Sentinel, Landsat)

## 📝 Notes techniques

### Performances
- Les images sont analysées par grille pour optimiser les performances
- Les polygones sont automatiquement simplifiés (max 500 features/catégorie)
- Pour de très grandes images, le traitement peut prendre quelques secondes

### Compatibilité navigateurs
- Chrome/Edge : ✅ Recommandé
- Firefox : ✅ Compatible
- Safari : ✅ Compatible
- Internet Explorer : ❌ Non supporté

### Limitations
- Taille maximale d'image : dépend de la mémoire du navigateur
- Classification basique par couleur (pas d'IA avancée dans cette version)
- Géoréférencement manuel requis

## 🤝 Contribution

Les contributions sont les bienvenues ! Pour contribuer :

1. Fork le projet
2. Créez une branche (`git checkout -b feature/amelioration`)
3. Committez vos changements (`git commit -m 'Ajout d'une fonctionnalité'`)
4. Push vers la branche (`git push origin feature/amelioration`)
5. Ouvrez une Pull Request

## 📄 Licence

Ce projet est open source et disponible pour usage éducatif et professionnel.

## 👨‍💻 Auteur

Développé avec expertise en géomatique et SIG.

## 🙏 Remerciements

- [Leaflet](https://leafletjs.com/) - Excellente bibliothèque de cartographie
- [OpenStreetMap](https://www.openstreetmap.org/) - Données cartographiques
- La communauté géomatique open source

---

**Astuce** : Pour de meilleurs résultats, utilisez des images satellites de haute qualité avec un bon contraste entre les différentes catégories d'objets.
