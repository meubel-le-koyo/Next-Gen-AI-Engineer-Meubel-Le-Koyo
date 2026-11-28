#!/usr/bin/env bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

# Check Python 3.11 or default python3
PYTHON_BIN="/opt/homebrew/bin/python3.11"
if [ ! -f "$PYTHON_BIN" ]; then
    PYTHON_BIN="python3"
fi

if [ ! -d ".venv" ]; then
    echo "==> Membuat virtual environment (.venv)..."
    $PYTHON_BIN -m venv .venv
fi

echo "==> Mengaktifkan virtual environment..."
source .venv/bin/activate

echo "==> Memeriksa & menginstal dependensi..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

if [ ! -f ".env" ]; then
    echo "==> Membuat file .env dari .env.example..."
    cp .env.example .env
fi

echo "==> Menjalankan AI Chatbot Microservice di http://localhost:8000 ..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
