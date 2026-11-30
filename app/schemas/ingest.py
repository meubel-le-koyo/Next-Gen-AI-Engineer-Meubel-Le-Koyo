from pydantic import BaseModel, Field
from typing import Optional

class IngestRequest(BaseModel):
    source_file: str = Field(default="dataset_faq_rag.csv", description="Nama file CSV dataset dalam direktori data/raw/")
    collection_name: Optional[str] = Field(default=None, description="Nama collection ChromaDB sasaran")
    force_reindex: bool = Field(default=False, description="Jika true, reset collection lama dan index ulang seluruh dokumen")

class IngestResponse(BaseModel):
    success: bool = Field(description="True jika proses ingestion berhasil")
    kb_documents_count: int = Field(description="Jumlah dokumen FAQ yang berhasil di-index")
    timestamp: str = Field(description="Waktu proses selesai (ISO format)")
