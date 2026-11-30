import os
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.ingest import IngestRequest, IngestResponse
from app.api.deps import verify_internal_auth
from app.services.vector_store import vector_store

router = APIRouter(prefix="/api/v1", tags=["Knowledge Base Ingestion"])

@router.post(
    "/ingest",
    response_model=IngestResponse,
    summary="Index ulang knowledge base FAQ ke ChromaDB",
    description="Membaca file dataset FAQ dan memperbarui koleksi vektor ChromaDB secara persisten."
)
def ingest_endpoint(
    req: IngestRequest,
    _auth: bool = Depends(verify_internal_auth)
):
    base_dir = Path(__file__).resolve().parents[3]
    raw_dir = (base_dir / "data" / "raw").resolve()
    requested_path = Path(req.source_file)
    target_path = (raw_dir / requested_path).resolve()

    if requested_path.is_absolute() or raw_dir not in target_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="source_file harus berada di direktori data/raw/."
        )
    if not target_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File sumber '{req.source_file}' tidak ditemukan."
        )

    try:
        count = vector_store.ingest_faq_csv(
            csv_file_path=target_path,
            force_reindex=req.force_reindex
        )
        return IngestResponse(
            success=True,
            kb_documents_count=count,
            timestamp=datetime.utcnow().isoformat() + "Z"
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gagal melakukan ingestion knowledge base."
        )
