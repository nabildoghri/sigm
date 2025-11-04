"""
Module de génération de fichiers GeoJSON à partir de masques de segmentation
Utilise shapely pour la manipulation géométrique
"""

import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import json
import logging
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union
from shapely import simplify

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GeoJSONGenerator:
    """
    Générateur de fichiers GeoJSON à partir de contours
    """

    def __init__(self, center_lat: float, center_lon: float, scale_km: float):
        """
        Initialise le générateur avec les paramètres de géoréférencement

        Args:
            center_lat: Latitude du centre de l'image
            center_lon: Longitude du centre de l'image
            scale_km: Échelle de l'image en kilomètres
        """
        self.center_lat = center_lat
        self.center_lon = center_lon
        self.scale_km = scale_km
        self.image_width = 0
        self.image_height = 0

        # Constantes de conversion
        self.km_per_degree_lat = 111.0  # Approximation
        self.km_per_degree_lon = 111.0 * np.cos(np.radians(center_lat))

    def set_image_dimensions(self, width: int, height: int):
        """
        Définit les dimensions de l'image
        """
        self.image_width = width
        self.image_height = height

    def pixel_to_geo(self, x: int, y: int) -> Tuple[float, float]:
        """
        Convertit les coordonnées pixel en coordonnées géographiques

        Args:
            x: Coordonnée x en pixels
            y: Coordonnée y en pixels

        Returns:
            Tuple (longitude, latitude)
        """
        # Normaliser les coordonnées (-0.5 à 0.5)
        norm_x = (x / self.image_width) - 0.5
        norm_y = (y / self.image_height) - 0.5

        # Convertir en degrés
        lat = self.center_lat - (norm_y * self.scale_km / self.km_per_degree_lat)
        lon = self.center_lon + (norm_x * self.scale_km / self.km_per_degree_lon)

        return (lon, lat)

    def contour_to_polygon(self, contour: np.ndarray) -> Optional[Polygon]:
        """
        Convertit un contour OpenCV en polygone Shapely

        Args:
            contour: Contour au format OpenCV

        Returns:
            Polygone Shapely ou None si invalide
        """
        try:
            # Extraire les coordonnées et convertir en géographiques
            points = []
            for point in contour:
                x, y = point[0]
                lon, lat = self.pixel_to_geo(x, y)
                points.append((lon, lat))

            # Fermer le polygone si nécessaire
            if len(points) > 0 and points[0] != points[-1]:
                points.append(points[0])

            # Créer le polygone
            if len(points) >= 4:  # Minimum 3 points + point de fermeture
                polygon = Polygon(points)

                # Vérifier la validité
                if polygon.is_valid and not polygon.is_empty:
                    return polygon

            return None

        except Exception as e:
            logger.warning(f"Erreur lors de la conversion du contour: {e}")
            return None

    def merge_close_polygons(self, polygons: List[Polygon],
                            distance_threshold: float = 0.0001) -> List[Polygon]:
        """
        Fusionne les polygones proches pour réduire le nombre de features

        Args:
            polygons: Liste de polygones
            distance_threshold: Distance maximale pour fusionner (en degrés)

        Returns:
            Liste de polygones fusionnés
        """
        if not polygons:
            return []

        try:
            # Créer des buffers pour fusionner les polygones proches
            buffered = [p.buffer(distance_threshold) for p in polygons]

            # Fusionner
            merged = unary_union(buffered)

            # Réduire les buffers
            if hasattr(merged, 'geoms'):
                # MultiPolygon
                result = [p.buffer(-distance_threshold) for p in merged.geoms]
            else:
                # Single Polygon
                result = [merged.buffer(-distance_threshold)]

            # Filtrer les polygones invalides ou vides
            result = [p for p in result if p.is_valid and not p.is_empty and p.area > 0]

            return result

        except Exception as e:
            logger.warning(f"Erreur lors de la fusion des polygones: {e}")
            return polygons

    def simplify_polygon(self, polygon: Polygon, tolerance: float = 0.00001) -> Polygon:
        """
        Simplifie un polygone pour réduire le nombre de points

        Args:
            polygon: Polygone à simplifier
            tolerance: Tolérance de simplification (en degrés)

        Returns:
            Polygone simplifié
        """
        try:
            simplified = simplify(polygon, tolerance, preserve_topology=True)
            if simplified.is_valid and not simplified.is_empty:
                return simplified
            return polygon
        except Exception as e:
            logger.warning(f"Erreur lors de la simplification: {e}")
            return polygon

    def contours_to_geojson(self, contours: List[np.ndarray],
                           category: str,
                           category_name: str,
                           merge: bool = True,
                           simplify_tolerance: float = 0.00001) -> Dict:
        """
        Convertit une liste de contours en GeoJSON

        Args:
            contours: Liste de contours OpenCV
            category: Identifiant de la catégorie
            category_name: Nom de la catégorie
            merge: Fusionner les polygones proches
            simplify_tolerance: Tolérance de simplification

        Returns:
            Dictionnaire GeoJSON
        """
        logger.info(f"Génération GeoJSON pour {category}: {len(contours)} contours")

        # Convertir les contours en polygones
        polygons = []
        for contour in contours:
            polygon = self.contour_to_polygon(contour)
            if polygon:
                polygons.append(polygon)

        logger.info(f"  {len(polygons)} polygones valides créés")

        # Fusionner les polygones proches si demandé
        if merge and len(polygons) > 1:
            polygons = self.merge_close_polygons(polygons)
            logger.info(f"  Après fusion: {len(polygons)} polygones")

        # Simplifier les polygones
        polygons = [self.simplify_polygon(p, simplify_tolerance) for p in polygons]

        # Limiter le nombre de features pour les performances
        max_features = 1000
        if len(polygons) > max_features:
            # Trier par aire décroissante et garder les plus grands
            polygons = sorted(polygons, key=lambda p: p.area, reverse=True)
            polygons = polygons[:max_features]
            logger.info(f"  Limitation à {max_features} features")

        # Créer les features GeoJSON
        features = []
        for idx, polygon in enumerate(polygons):
            try:
                feature = {
                    "type": "Feature",
                    "properties": {
                        "id": idx,
                        "category": category,
                        "name": category_name,
                        "area_deg2": round(polygon.area, 8),
                        "perimeter_deg": round(polygon.length, 8),
                        "timestamp": datetime.now().isoformat()
                    },
                    "geometry": mapping(polygon)
                }
                features.append(feature)
            except Exception as e:
                logger.warning(f"Erreur lors de la création de la feature {idx}: {e}")

        # Créer le FeatureCollection
        geojson = {
            "type": "FeatureCollection",
            "features": features,
            "metadata": {
                "category": category,
                "category_name": category_name,
                "feature_count": len(features),
                "center_lat": self.center_lat,
                "center_lon": self.center_lon,
                "scale_km": self.scale_km,
                "image_width": self.image_width,
                "image_height": self.image_height,
                "generated_at": datetime.now().isoformat(),
                "crs": {
                    "type": "name",
                    "properties": {
                        "name": "EPSG:4326"
                    }
                }
            }
        }

        logger.info(f"GeoJSON créé pour {category}: {len(features)} features")
        return geojson

    def calculate_bounds(self, geojson: Dict) -> Dict:
        """
        Calcule les limites (bbox) d'un GeoJSON

        Args:
            geojson: Dictionnaire GeoJSON

        Returns:
            Dictionnaire avec les limites
        """
        if not geojson.get('features'):
            return {
                'min_lon': self.center_lon,
                'min_lat': self.center_lat,
                'max_lon': self.center_lon,
                'max_lat': self.center_lat
            }

        min_lon = min_lat = float('inf')
        max_lon = max_lat = float('-inf')

        for feature in geojson['features']:
            try:
                geom = shape(feature['geometry'])
                bounds = geom.bounds  # (minx, miny, maxx, maxy)

                min_lon = min(min_lon, bounds[0])
                min_lat = min(min_lat, bounds[1])
                max_lon = max(max_lon, bounds[2])
                max_lat = max(max_lat, bounds[3])
            except Exception as e:
                logger.warning(f"Erreur lors du calcul des limites: {e}")

        return {
            'min_lon': min_lon,
            'min_lat': min_lat,
            'max_lon': max_lon,
            'max_lat': max_lat
        }

    def save_geojson(self, geojson: Dict, output_path: str):
        """
        Sauvegarde un GeoJSON dans un fichier

        Args:
            geojson: Dictionnaire GeoJSON
            output_path: Chemin du fichier de sortie
        """
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(geojson, f, ensure_ascii=False, indent=2)
            logger.info(f"GeoJSON sauvegardé: {output_path}")
        except Exception as e:
            logger.error(f"Erreur lors de la sauvegarde: {e}")
            raise

    def validate_geojson(self, geojson: Dict) -> Tuple[bool, List[str]]:
        """
        Valide un GeoJSON

        Args:
            geojson: Dictionnaire GeoJSON

        Returns:
            Tuple (valide, liste d'erreurs)
        """
        errors = []

        # Vérifier la structure de base
        if geojson.get('type') != 'FeatureCollection':
            errors.append("Type doit être 'FeatureCollection'")

        if 'features' not in geojson:
            errors.append("Clé 'features' manquante")
            return False, errors

        # Vérifier chaque feature
        for idx, feature in enumerate(geojson['features']):
            if feature.get('type') != 'Feature':
                errors.append(f"Feature {idx}: type doit être 'Feature'")

            if 'geometry' not in feature:
                errors.append(f"Feature {idx}: clé 'geometry' manquante")

            if 'properties' not in feature:
                errors.append(f"Feature {idx}: clé 'properties' manquante")

        return len(errors) == 0, errors
