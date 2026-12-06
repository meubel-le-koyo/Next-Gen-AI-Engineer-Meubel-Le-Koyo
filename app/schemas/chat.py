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

class ProductRecommendation(BaseModel):
    """Product row returned by Neon-backed recommendations."""

    product_id: int = Field(description="ID produk dari products.id")
    name: str = Field(description="Nama produk")
    category: str = Field(description="Kategori produk")
    price: int = Field(description="Harga produk dalam rupiah")
    image: str = Field(default="", description="URL gambar utama produk")
    images: List[str] = Field(default_factory=list, description="Daftar URL gambar produk")
    description: str = Field(default="", description="Deskripsi produk")
    material: str = Field(default="", description="Material produk")
    production_time: str = Field(default="", description="Estimasi waktu produksi")
    stock_status: str = Field(default="", description="Status stok dari database")
    featured: bool = Field(default=False, description="Penanda produk unggulan")
    created_at: str = Field(description="Waktu produk dibuat dalam format ISO 8601")


class ChatResponse(BaseModel):
    reply: str = Field(description="Jawaban final yang sopan dan faktual dari chatbot")
    intent: str = Field(description="Intent terdeteksi: tanya_produk, sistem_tabung, custom_order, out_of_scope")
    is_out_of_scope: bool = Field(description="True jika pertanyaan di luar lingkup mebel kayu jati Meubel Le' Koyo")
    sources: List[SourceDocument] = Field(default_factory=list, description="Dokumen sumber pengetahuan yang digunakan")
    products: List[ProductRecommendation] = Field(
        default_factory=list,
        description=(
            "Maksimal 3 rekomendasi produk relevan dengan stock_status Tersedia. "
            "Kosong jika tidak ada produk atau database tidak tersedia."
        ),
    )
    whatsapp_action: WhatsAppAction = Field(description="Detail rute WhatsApp ke Owner Pak Nanang Suryadi")
    cached: bool = Field(default=False, description="True jika jawaban diambil dari local cache")
    latency_ms: int = Field(description="Waktu eksekusi dalam milidetik")
