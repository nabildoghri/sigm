"""
Backend FastAPI pour l'application SIG d'analyse d'images satellites
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Dict, List, Optional
import os
import shutil
import uuid
from datetime import datetime
import logging
import json

from image_processor import SatelliteImageProcessor
from geojson_generator import GeoJSONGenerator

# Configuration du logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialisation de l'application FastAPI
app = FastAPI(
    title="SIG Satellite Image Processor API",
    description="API pour le traitement d'images satellites et la génération de GeoJSON",
    version="1.0.0"
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production, spécifier les origines autorisées
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dossiers pour les fichiers
UPLOAD_DIR = "uploads"
OUTPUT_DIR = "output"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Stockage en mémoire des sessions de traitement
processing_sessions = {}


# Modèles Pydantic
class ProcessingRequest(BaseModel):
    session_id: str
    center_lat: float
    center_lon: float
    scale_km: float
    merge_polygons: bool = True
    simplify_tolerance: float = 0.00001


class ProcessingResponse(BaseModel):
    session_id: str
    status: str
    message: str
    statistics: Optional[Dict] = None


class GeoJSONRequest(BaseModel):
    session_id: str
    category: str


# Endpoints

@app.get("/")
async def root():
    """
    Endpoint racine - Information sur l'API
    """
    return {
        "name": "SIG Satellite Image Processor API",
        "version": "1.0.0",
        "description": "API pour le traitement d'images satellites et la génération de GeoJSON",
        "endpoints": {
            "POST /upload": "Upload d'une image satellite",
            "POST /process": "Traitement de l'image et segmentation",
            "GET /statistics/{session_id}": "Obtenir les statistiques de traitement",
            "POST /geojson/generate": "Générer un GeoJSON pour une catégorie",
            "GET /geojson/download/{session_id}/{category}": "Télécharger un GeoJSON",
            "GET /geojson/all/{session_id}": "Obtenir tous les GeoJSON",
            "GET /categories": "Liste des catégories disponibles"
        }
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}


@app.get("/categories")
async def get_categories():
    """
    Retourne la liste des catégories disponibles
    """
    processor = SatelliteImageProcessor()
    return {
        "categories": processor.CATEGORIES
    }


@app.post("/upload")
async def upload_image(file: UploadFile = File(...)):
    """
    Upload d'une image satellite

    Args:
        file: Fichier image à uploader

    Returns:
        session_id pour référencer cette image dans les appels suivants
    """
    try:
        # Vérifier le type de fichier
        if not file.content_type.startswith('image/'):
            raise HTTPException(
                status_code=400,
                detail="Le fichier doit être une image"
            )

        # Générer un ID de session unique
        session_id = str(uuid.uuid4())

        # Sauvegarder l'image
        file_extension = os.path.splitext(file.filename)[1]
        file_path = os.path.join(UPLOAD_DIR, f"{session_id}{file_extension}")

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Créer une entrée dans les sessions
        processing_sessions[session_id] = {
            "image_path": file_path,
            "original_filename": file.filename,
            "upload_time": datetime.now().isoformat(),
            "status": "uploaded",
            "geojson_files": {},
            "statistics": {},
            "processing_params": {}
        }

        logger.info(f"Image uploadée: {session_id} - {file.filename}")

        return {
            "session_id": session_id,
            "filename": file.filename,
            "message": "Image uploadée avec succès"
        }

    except Exception as e:
        logger.error(f"Erreur lors de l'upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/process", response_model=ProcessingResponse)
async def process_image(request: ProcessingRequest):
    """
    Traite une image uploadée et génère les masques de segmentation

    Args:
        request: Paramètres de traitement

    Returns:
        Statistiques de traitement
    """
    try:
        session_id = request.session_id

        # Vérifier que la session existe
        if session_id not in processing_sessions:
            raise HTTPException(
                status_code=404,
                detail="Session non trouvée"
            )

        session = processing_sessions[session_id]

        # Initialiser le processeur
        processor = SatelliteImageProcessor()

        # Charger l'image
        image_path = session["image_path"]
        if not processor.load_image(image_path):
            raise HTTPException(
                status_code=500,
                detail="Erreur lors du chargement de l'image"
            )

        # Prétraiter l'image
        processor.preprocess_image()

        # Segmenter toutes les catégories
        masks = processor.process_all_categories()

        # Calculer les statistiques
        stats = processor.get_statistics()

        # Initialiser le générateur GeoJSON
        generator = GeoJSONGenerator(
            center_lat=request.center_lat,
            center_lon=request.center_lon,
            scale_km=request.scale_km
        )
        generator.set_image_dimensions(processor.width, processor.height)

        # Générer les GeoJSON pour chaque catégorie
        geojson_data = {}
        output_session_dir = os.path.join(OUTPUT_DIR, session_id)
        os.makedirs(output_session_dir, exist_ok=True)

        for category, mask in masks.items():
            # Extraire les contours
            contours = processor.get_contours_from_mask(mask, simplify=True)

            if len(contours) > 0:
                # Générer le GeoJSON
                category_name = processor.CATEGORIES[category]['name']
                geojson = generator.contours_to_geojson(
                    contours=contours,
                    category=category,
                    category_name=category_name,
                    merge=request.merge_polygons,
                    simplify_tolerance=request.simplify_tolerance
                )

                # Sauvegarder le GeoJSON
                output_file = os.path.join(
                    output_session_dir,
                    f"{category}.geojson"
                )
                generator.save_geojson(geojson, output_file)

                geojson_data[category] = output_file

        # Mettre à jour la session (ne pas stocker les objets processor/generator)
        session["status"] = "processed"
        session["geojson_files"] = geojson_data
        session["statistics"] = stats
        session["processing_params"] = {
            "center_lat": request.center_lat,
            "center_lon": request.center_lon,
            "scale_km": request.scale_km
        }

        logger.info(f"Image traitée: {session_id}")
        logger.info(f"GeoJSON files: {list(geojson_data.keys())}")

        return ProcessingResponse(
            session_id=session_id,
            status="success",
            message="Traitement terminé avec succès",
            statistics=stats
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du traitement: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/statistics/{session_id}")
async def get_statistics(session_id: str):
    """
    Obtient les statistiques de traitement pour une session

    Args:
        session_id: ID de la session

    Returns:
        Statistiques de traitement
    """
    try:
        if session_id not in processing_sessions:
            raise HTTPException(status_code=404, detail="Session non trouvée")

        session = processing_sessions[session_id]

        if session["status"] != "processed":
            raise HTTPException(
                status_code=400,
                detail="L'image n'a pas encore été traitée"
            )

        return {
            "session_id": session_id,
            "statistics": session.get("statistics", {}),
            "processing_params": session.get("processing_params", {})
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des statistiques: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/geojson/{session_id}/{category}")
async def get_geojson(session_id: str, category: str):
    """
    Obtient le GeoJSON pour une catégorie spécifique

    Args:
        session_id: ID de la session
        category: Catégorie à récupérer

    Returns:
        Contenu du GeoJSON
    """
    try:
        if session_id not in processing_sessions:
            raise HTTPException(status_code=404, detail="Session non trouvée")

        session = processing_sessions[session_id]

        if session["status"] != "processed":
            raise HTTPException(
                status_code=400,
                detail="L'image n'a pas encore été traitée"
            )

        geojson_files = session.get("geojson_files", {})

        if category not in geojson_files:
            raise HTTPException(
                status_code=404,
                detail=f"Catégorie '{category}' non trouvée"
            )

        geojson_path = geojson_files[category]

        with open(geojson_path, 'r', encoding='utf-8') as f:
            geojson_data = json.load(f)

        return geojson_data

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération du GeoJSON: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/geojson/download/{session_id}/{category}")
async def download_geojson(session_id: str, category: str):
    """
    Télécharge le GeoJSON pour une catégorie spécifique

    Args:
        session_id: ID de la session
        category: Catégorie à télécharger

    Returns:
        Fichier GeoJSON
    """
    try:
        if session_id not in processing_sessions:
            raise HTTPException(status_code=404, detail="Session non trouvée")

        session = processing_sessions[session_id]

        if session["status"] != "processed":
            raise HTTPException(
                status_code=400,
                detail="L'image n'a pas encore été traitée"
            )

        geojson_files = session.get("geojson_files", {})

        if category not in geojson_files:
            raise HTTPException(
                status_code=404,
                detail=f"Catégorie '{category}' non trouvée"
            )

        geojson_path = geojson_files[category]

        return FileResponse(
            path=geojson_path,
            filename=f"{category}.geojson",
            media_type="application/json"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors du téléchargement du GeoJSON: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/geojson/all/{session_id}")
async def get_all_geojson(session_id: str):
    """
    Obtient tous les GeoJSON pour une session

    Args:
        session_id: ID de la session

    Returns:
        Dictionnaire avec tous les GeoJSON
    """
    try:
        logger.info(f"get_all_geojson appelé pour session: {session_id}")
        logger.info(f"Sessions disponibles: {list(processing_sessions.keys())}")

        if session_id not in processing_sessions:
            logger.error(f"Session {session_id} non trouvée!")
            raise HTTPException(status_code=404, detail="Session non trouvée")

        session = processing_sessions[session_id]
        logger.info(f"Session status: {session.get('status')}")

        if session["status"] != "processed":
            raise HTTPException(
                status_code=400,
                detail="L'image n'a pas encore été traitée"
            )

        geojson_files = session.get("geojson_files", {})
        logger.info(f"Fichiers GeoJSON disponibles: {list(geojson_files.keys())}")
        all_geojson = {}

        for category, geojson_path in geojson_files.items():
            with open(geojson_path, 'r', encoding='utf-8') as f:
                all_geojson[category] = json.load(f)

        return {
            "session_id": session_id,
            "geojson_data": all_geojson,
            "statistics": session.get("statistics", {}),
            "processing_params": session.get("processing_params", {})
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des GeoJSON: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    """
    Supprime une session et ses fichiers associés

    Args:
        session_id: ID de la session à supprimer

    Returns:
        Message de confirmation
    """
    try:
        if session_id not in processing_sessions:
            raise HTTPException(status_code=404, detail="Session non trouvée")

        session = processing_sessions[session_id]

        # Supprimer l'image uploadée
        if os.path.exists(session["image_path"]):
            os.remove(session["image_path"])

        # Supprimer les fichiers GeoJSON
        output_session_dir = os.path.join(OUTPUT_DIR, session_id)
        if os.path.exists(output_session_dir):
            shutil.rmtree(output_session_dir)

        # Supprimer la session de la mémoire
        del processing_sessions[session_id]

        logger.info(f"Session supprimée: {session_id}")

        return {
            "message": "Session supprimée avec succès",
            "session_id": session_id
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Erreur lors de la suppression de la session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
