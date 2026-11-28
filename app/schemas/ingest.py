from pydantic import BaseModel, Field
from typing import Optional

class IngestRequest(BaseModel):
    source_file: str = Field(default="dataset_faq_rag.csv", description="Nama file CSV dataset dalam direktori data/raw/")
    collection_name: Optional[str] = Field(default=None, description="Nama collection ChromaDB sasaran")
    force_reindex: bool = Field(default=False, description="Jika true, reset collection lama dan index ulang seluruh dokumen")

class IngestResponse(BaseModel):
    status: str = Field(description="Status proses ingestion ('success' atau 'error')")
    collection_name: str = Field(description="Nama collection ChromaDB yang terisi")
    total_documents_indexed: int = Field(description="Jumlah dokumen FAQ/katalog yang berhasil di-index")
    timestamp: str = Field(description="Waktu proses selesai (ISO format)")
