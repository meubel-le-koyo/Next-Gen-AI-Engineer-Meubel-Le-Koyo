import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config import get_settings
from app.api.v1.health import router as health_router
from app.api.v1.chat import router as chat_router
from app.api.v1.ingest import router as ingest_router
from app.services.vector_store import vector_store

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ai_service")
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application startup & shutdown events:
    - Automatically checks and indexes FAQ dataset if vector DB is empty
    """
    logger.info("Memulai AI Chatbot Microservice Meubel Le' Koyo...")
    try:
        current_count = vector_store.count()
        logger.info(f"ChromaDB aktif. Dokumen terindeks saat ini: {current_count}")
        if current_count == 0:
            logger.info("ChromaDB kosong. Melakukan auto-ingest dataset_faq_rag.csv...")
            base_dir = os.path.dirname(os.path.dirname(__file__))
            default_csv = os.path.join(base_dir, "data", "raw", "dataset_faq_rag.csv")
            if os.path.exists(default_csv):
                indexed = vector_store.ingest_faq_csv(default_csv)
                logger.info(f"Auto-ingest selesai. {indexed} dokumen FAQ berhasil disimpan ke ChromaDB.")
            else:
                logger.warning(f"File {default_csv} tidak ditemukan saat startup.")
    except Exception as e:
        logger.error(f"Peringatan saat inisialisasi ChromaDB: {e}")

    yield
    logger.info("AI Chatbot Microservice dihentikan.")

app = FastAPI(
    title="Meubel Le' Koyo - AI Chatbot Microservice",
    description=(
        "REST API Cerdas berbasis RAG (Retrieval-Augmented Generation) "
        "untuk asisten belanja dan informasi mebel kayu jati & mahoni Meubel Le' Koyo Jambi. "
        "Capstone Project A26-CS019 (Ahmad Sefriadi & Nabilla Puti Jasmine)."
    ),
    version="1.0.0",
    lifespan=lifespan
)

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=400,
        content={"error": "Invalid request payload", "details": exc.errors()},
    )

# CORS Middleware (Integrasi Frontend React & Backend Express)
allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "x-internal-key"],
)

# Static files for local interactive testing UI
static_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Register Routers
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(ingest_router)

@app.get("/", summary="Root endpoint - Web Testing Interface")
def root_view():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {
        "service": "Meubel Le' Koyo AI Chatbot Microservice",
        "status": "online",
        "docs_url": "/docs"
    }
