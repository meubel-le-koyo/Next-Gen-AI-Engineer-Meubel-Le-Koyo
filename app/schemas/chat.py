from pydantic import BaseModel, Field
from typing import Literal, Optional, List

class Message(BaseModel):
    role: Literal["user", "assistant"] = Field(description="Role pengirim pesan")
    content: str = Field(..., min_length=1, max_length=4000, description="Isi pesan teks")

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500, description="Pertanyaan atau pesan dari calon pembeli")
    history: List[Message] = Field(default_factory=list, max_length=10, description="Riwayat obrolan sebelumnya untuk konteks multi-turn")
    session_id: str = Field(..., description="Identifier sesi percakapan (UUID, wajib untuk tracking & history persistence ke backend)")

class SourceDocument(BaseModel):
    id_faq: str = Field(description="ID dokumen FAQ referensi (misal: FAQ-01)")
    topik: str = Field(description="Topik FAQ")
    score: float = Field(description="Similarity score pencarian ChromaDB")

class WhatsAppAction(BaseModel):
    recommended: bool = Field(description="True jika percakapan disarankan dilanjutkan ke WhatsApp Owner")
    phone: Optional[str] = Field(default=None, description="Nomor WhatsApp resmi Pak Nanang Suryadi")
    url: Optional[str] = Field(default=None, description="Tautan Click-to-Chat WhatsApp dengan pre-filled text")

class ChatResponse(BaseModel):
    reply: str = Field(description="Jawaban final yang sopan dan faktual dari chatbot")
    intent: str = Field(description="Intent terdeteksi: tanya_produk, sistem_tabung, custom_order, out_of_scope")
    is_out_of_scope: bool = Field(description="True jika pertanyaan di luar lingkup mebel kayu jati Meubel Le' Koyo")
    sources: List[SourceDocument] = Field(default=[], description="Dokumen sumber pengetahuan yang digunakan")
    whatsapp_action: WhatsAppAction = Field(description="Detail rute WhatsApp ke Owner Pak Nanang Suryadi")
    cached: bool = Field(default=False, description="True jika jawaban diambil dari local cache")
    latency_ms: int = Field(description="Waktu eksekusi dalam milidetik")
