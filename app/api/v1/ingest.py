import os
from datetime import datetime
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
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    target_path = os.path.join(base_dir, "data", "raw", req.source_file)

    # Fallback to root directory if not found in data/raw/
    if not os.path.exists(target_path):
        root_path = os.path.join(os.path.dirname(base_dir), req.source_file)
        if os.path.exists(root_path):
            target_path = root_path
        else:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"File sumber '{req.source_file}' tidak ditemukan di data/raw/ maupun direktori proyek."
            )

    try:
        count = vector_store.ingest_faq_csv(
            csv_file_path=target_path,
            force_reindex=req.force_reindex
        )
        return IngestResponse(
            status="success",
            collection_name=vector_store.collection_name,
            total_documents_indexed=count,
            timestamp=datetime.utcnow().isoformat() + "Z"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gagal melakukan ingestion knowledge base: {str(e)}"
        )
