#!/bin/bash

# Script de démarrage de l'application SIG

echo "🛰️  SIGM - Démarrage de l'application"
echo "======================================"
echo ""

# Vérifier si Python est installé
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 n'est pas installé"
    exit 1
fi

echo "✅ Python 3 trouvé: $(python3 --version)"

# Vérifier si l'environnement virtuel existe
if [ ! -d "venv" ]; then
    echo "📦 Création de l'environnement virtuel..."
    python3 -m venv venv
fi

# Activer l'environnement virtuel
echo "🔌 Activation de l'environnement virtuel..."
source venv/bin/activate

# Installer les dépendances
echo "📥 Installation des dépendances..."
pip install -r requirements.txt

# Créer les dossiers nécessaires
mkdir -p uploads output

echo ""
echo "🚀 Démarrage du serveur backend FastAPI..."
echo "📡 API disponible sur: http://localhost:8000"
echo "📖 Documentation API: http://localhost:8000/docs"
echo ""
echo "👉 Ouvrez index.html dans votre navigateur pour utiliser l'application"
echo ""
echo "Pour arrêter le serveur, appuyez sur Ctrl+C"
echo ""

# Démarrer le serveur
cd backend && uvicorn main:app --reload --host 0.0.0.0 --port 8000
