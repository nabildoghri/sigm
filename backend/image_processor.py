"""
Module de traitement d'images satellites avec segmentation avancée
Utilise des algorithmes de traitement d'image professionnels
"""

import numpy as np
import cv2
from sklearn.cluster import KMeans
from skimage import measure, morphology
from skimage.filters import gaussian
from skimage.segmentation import slic, felzenszwalb
from typing import Dict, List, Tuple, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SatelliteImageProcessor:
    """
    Processeur d'images satellites avec segmentation avancée
    """

    # Définition des catégories et leurs critères de classification
    CATEGORIES = {
        'roads': {'name': 'Routes', 'icon': '🛣️'},
        'buildings': {'name': 'Bâtiments', 'icon': '🏢'},
        'fields': {'name': 'Champs', 'icon': '🌾'},
        'water': {'name': 'Cours d\'eau', 'icon': '🌊'},
        'vegetation': {'name': 'Végétation', 'icon': '🌳'},
        'bare_soil': {'name': 'Sol nu', 'icon': '🏜️'}
    }

    def __init__(self):
        self.image = None
        self.image_rgb = None
        self.image_hsv = None
        self.segmentation_masks = {}
        self.height = 0
        self.width = 0

    def load_image(self, image_path: str) -> bool:
        """
        Charge une image depuis un chemin
        """
        try:
            self.image = cv2.imread(image_path)
            if self.image is None:
                raise ValueError("Impossible de charger l'image")

            # Convertir BGR vers RGB
            self.image_rgb = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)

            # Convertir RGB vers HSV pour une meilleure segmentation
            self.image_hsv = cv2.cvtColor(self.image, cv2.COLOR_BGR2HSV)

            self.height, self.width = self.image.shape[:2]
            logger.info(f"Image chargée: {self.width}x{self.height}")

            return True
        except Exception as e:
            logger.error(f"Erreur lors du chargement de l'image: {e}")
            return False

    def preprocess_image(self) -> np.ndarray:
        """
        Prétraitement de l'image pour améliorer la segmentation
        """
        # Réduction du bruit avec filtre gaussien
        denoised = gaussian(self.image_rgb, sigma=1, channel_axis=-1)
        denoised = (denoised * 255).astype(np.uint8)

        # Égalisation d'histogramme adaptative (CLAHE) sur chaque canal
        lab = cv2.cvtColor(denoised, cv2.COLOR_RGB2LAB)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        enhanced = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)

        return enhanced

    def segment_water(self) -> np.ndarray:
        """
        Segmentation des zones d'eau (rivières, lacs)
        Basée sur la teinte bleue et la réflectance
        """
        hsv = self.image_hsv

        # Plages HSV pour l'eau
        # Eau claire (bleu vif)
        lower_blue1 = np.array([90, 50, 50])
        upper_blue1 = np.array([130, 255, 255])

        # Eau sombre (bleu foncé)
        lower_blue2 = np.array([90, 30, 30])
        upper_blue2 = np.array([130, 255, 180])

        mask1 = cv2.inRange(hsv, lower_blue1, upper_blue1)
        mask2 = cv2.inRange(hsv, lower_blue2, upper_blue2)

        water_mask = cv2.bitwise_or(mask1, mask2)

        # Morphologie pour nettoyer le masque
        kernel = np.ones((5, 5), np.uint8)
        water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_CLOSE, kernel)
        water_mask = cv2.morphologyEx(water_mask, cv2.MORPH_OPEN, kernel)

        # Éliminer les petits objets
        water_mask = morphology.remove_small_objects(
            water_mask.astype(bool), min_size=100
        ).astype(np.uint8) * 255

        return water_mask

    def segment_vegetation(self) -> np.ndarray:
        """
        Segmentation de la végétation
        Utilise l'indice NDVI approximé et la teinte verte
        """
        # NDVI approximé en RGB: (G - R) / (G + R)
        rgb = self.image_rgb.astype(float)
        red = rgb[:, :, 0] + 1  # +1 pour éviter division par zéro
        green = rgb[:, :, 1] + 1

        ndvi = (green - red) / (green + red)
        ndvi_normalized = ((ndvi + 1) * 127.5).astype(np.uint8)

        # Seuillage adaptatif sur NDVI
        _, ndvi_mask = cv2.threshold(
            ndvi_normalized, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )

        # Masque HSV pour la végétation (vert)
        hsv = self.image_hsv
        lower_green = np.array([35, 40, 40])
        upper_green = np.array([85, 255, 255])
        hsv_mask = cv2.inRange(hsv, lower_green, upper_green)

        # Combiner les deux masques
        veg_mask = cv2.bitwise_and(ndvi_mask, hsv_mask)

        # Morphologie
        kernel = np.ones((5, 5), np.uint8)
        veg_mask = cv2.morphologyEx(veg_mask, cv2.MORPH_CLOSE, kernel)

        # Éliminer les petits objets
        veg_mask = morphology.remove_small_objects(
            veg_mask.astype(bool), min_size=150
        ).astype(np.uint8) * 255

        return veg_mask

    def segment_roads(self) -> np.ndarray:
        """
        Segmentation des routes (surfaces grises linéaires)
        """
        # Convertir en niveaux de gris
        gray = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)

        # Égalisation adaptative
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Détection de lignes avec filtre de Canny
        edges = cv2.Canny(enhanced, 50, 150)

        # Dilatation pour connecter les segments
        kernel = np.ones((3, 3), np.uint8)
        dilated = cv2.dilate(edges, kernel, iterations=2)

        # Masque pour les zones grises (faible saturation)
        hsv = self.image_hsv
        lower_gray = np.array([0, 0, 50])
        upper_gray = np.array([180, 50, 200])
        gray_mask = cv2.inRange(hsv, lower_gray, upper_gray)

        # Combiner détection de bords et zones grises
        roads_mask = cv2.bitwise_and(dilated, gray_mask)

        # Morphologie pour nettoyer
        kernel = np.ones((3, 15), np.uint8)  # Kernel horizontal pour routes
        roads_mask = cv2.morphologyEx(roads_mask, cv2.MORPH_CLOSE, kernel)

        kernel_v = np.ones((15, 3), np.uint8)  # Kernel vertical
        roads_mask2 = cv2.morphologyEx(roads_mask, cv2.MORPH_CLOSE, kernel_v)

        roads_mask = cv2.bitwise_or(roads_mask, roads_mask2)

        return roads_mask

    def segment_buildings(self) -> np.ndarray:
        """
        Segmentation des bâtiments (formes rectangulaires, couleurs variées)
        """
        # Convertir en niveaux de gris
        gray = cv2.cvtColor(self.image, cv2.COLOR_BGR2GRAY)

        # Détection de contours avec Canny
        edges = cv2.Canny(gray, 30, 100)

        # Détection de formes rectangulaires
        contours, _ = cv2.findContours(
            edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        building_mask = np.zeros((self.height, self.width), dtype=np.uint8)

        for contour in contours:
            # Filtrer par aire
            area = cv2.contourArea(contour)
            if area < 200 or area > (self.width * self.height * 0.1):
                continue

            # Approximation polygonale
            peri = cv2.arcLength(contour, True)
            approx = cv2.approxPolyDP(contour, 0.04 * peri, True)

            # Vérifier la rectangularité
            if len(approx) >= 4:
                # Calculer le ratio hauteur/largeur
                x, y, w, h = cv2.boundingRect(approx)
                aspect_ratio = float(w) / h if h > 0 else 0

                # Filtrer les formes trop allongées (probablement des routes)
                if 0.2 < aspect_ratio < 5.0:
                    cv2.drawContours(building_mask, [contour], -1, 255, -1)

        # Masque couleur (zones claires, faible saturation)
        hsv = self.image_hsv
        lower_building = np.array([0, 0, 120])
        upper_building = np.array([180, 80, 255])
        color_mask = cv2.inRange(hsv, lower_building, upper_building)

        # Combiner forme et couleur
        building_mask = cv2.bitwise_and(building_mask, color_mask)

        # Morphologie
        kernel = np.ones((5, 5), np.uint8)
        building_mask = cv2.morphologyEx(building_mask, cv2.MORPH_CLOSE, kernel)

        return building_mask

    def segment_fields(self) -> np.ndarray:
        """
        Segmentation des champs agricoles (zones uniformes, jaune/brun)
        """
        hsv = self.image_hsv

        # Plages HSV pour les champs (jaune, brun clair)
        lower_field1 = np.array([15, 30, 80])
        upper_field1 = np.array([35, 255, 255])

        # Champs verts clairs (différent de végétation dense)
        lower_field2 = np.array([35, 20, 100])
        upper_field2 = np.array([75, 100, 255])

        mask1 = cv2.inRange(hsv, lower_field1, upper_field1)
        mask2 = cv2.inRange(hsv, lower_field2, upper_field2)

        field_mask = cv2.bitwise_or(mask1, mask2)

        # Morphologie pour unifier les zones
        kernel = np.ones((7, 7), np.uint8)
        field_mask = cv2.morphologyEx(field_mask, cv2.MORPH_CLOSE, kernel)

        # Éliminer les petits objets
        field_mask = morphology.remove_small_objects(
            field_mask.astype(bool), min_size=500
        ).astype(np.uint8) * 255

        return field_mask

    def segment_bare_soil(self) -> np.ndarray:
        """
        Segmentation du sol nu (zones sans végétation, brun)
        """
        hsv = self.image_hsv

        # Plages HSV pour le sol nu (brun, beige)
        lower_soil = np.array([10, 20, 50])
        upper_soil = np.array([25, 150, 200])

        soil_mask = cv2.inRange(hsv, lower_soil, upper_soil)

        # Morphologie
        kernel = np.ones((7, 7), np.uint8)
        soil_mask = cv2.morphologyEx(soil_mask, cv2.MORPH_CLOSE, kernel)

        # Éliminer les petits objets
        soil_mask = morphology.remove_small_objects(
            soil_mask.astype(bool), min_size=300
        ).astype(np.uint8) * 255

        return soil_mask

    def process_all_categories(self) -> Dict[str, np.ndarray]:
        """
        Traite toutes les catégories et retourne les masques
        """
        logger.info("Début de la segmentation...")

        # Segmentation de chaque catégorie
        masks = {
            'water': self.segment_water(),
            'vegetation': self.segment_vegetation(),
            'roads': self.segment_roads(),
            'buildings': self.segment_buildings(),
            'fields': self.segment_fields(),
            'bare_soil': self.segment_bare_soil()
        }

        # Résoudre les conflits (priorités)
        # Ordre de priorité: eau > routes > bâtiments > végétation > champs > sol nu
        priority_order = ['water', 'roads', 'buildings', 'vegetation', 'fields', 'bare_soil']

        combined_mask = np.zeros((self.height, self.width), dtype=np.uint8)

        for category in reversed(priority_order):
            combined_mask = np.where(masks[category] > 0, 0, combined_mask)

        # Réappliquer les masques dans l'ordre de priorité
        final_masks = {}
        used_pixels = np.zeros((self.height, self.width), dtype=bool)

        for category in priority_order:
            # Masquer les pixels déjà utilisés
            clean_mask = np.where(used_pixels, 0, masks[category])
            final_masks[category] = clean_mask

            # Marquer ces pixels comme utilisés
            used_pixels = np.logical_or(used_pixels, clean_mask > 0)

        self.segmentation_masks = final_masks
        logger.info("Segmentation terminée")

        return final_masks

    def get_contours_from_mask(self, mask: np.ndarray,
                                simplify: bool = True) -> List[np.ndarray]:
        """
        Extrait les contours d'un masque binaire
        """
        # Trouver les contours
        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        if simplify:
            # Simplifier les contours
            simplified = []
            for contour in contours:
                # Filtrer les contours trop petits
                if cv2.contourArea(contour) < 50:
                    continue

                # Approximation de Douglas-Peucker
                epsilon = 0.005 * cv2.arcLength(contour, True)
                approx = cv2.approxPolyDP(contour, epsilon, True)

                simplified.append(approx)

            return simplified

        return contours

    def get_statistics(self) -> Dict[str, Dict]:
        """
        Calcule les statistiques pour chaque catégorie
        """
        stats = {}

        for category, mask in self.segmentation_masks.items():
            # Nombre de pixels
            pixel_count = np.sum(mask > 0)

            # Nombre de features (contours)
            contours = self.get_contours_from_mask(mask)
            feature_count = len(contours)

            # Pourcentage de couverture
            coverage = (pixel_count / (self.height * self.width)) * 100

            stats[category] = {
                'pixel_count': int(pixel_count),
                'feature_count': feature_count,
                'coverage_percent': round(coverage, 2),
                'name': self.CATEGORIES[category]['name']
            }

        return stats
