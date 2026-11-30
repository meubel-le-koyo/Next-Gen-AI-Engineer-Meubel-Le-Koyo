from datetime import datetime, timezone
from fastapi import APIRouter
from app.config import get_settings
from app.services.vector_store import vector_store

settings = get_settings()
router = APIRouter(tags=["Health"])

@router.get("/health", summary="Pemeriksaan status microservice AI")
def health_check():
    """
    Returns service health, configured models, and vector database status.
    """
    kb_count = 0
    try:
        kb_count = vector_store.count()
        vdb_status = "connected"
    except Exception as e:
        vdb_status = f"error: {str(e)}"

    return {
        "status": "ok",
        "service": "meubel-lekoyo-ai-service",
        "version": "1.0.0",
        "vector_db": vdb_status,
        "kb_documents_count": kb_count,
        "llm_provider": "gemini",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    }
