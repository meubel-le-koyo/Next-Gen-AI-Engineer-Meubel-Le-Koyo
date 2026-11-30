from fastapi import APIRouter, Depends
from app.schemas.chat import ChatRequest, ChatResponse
from app.api.deps import verify_internal_auth, verify_rate_limit
from app.services.rag_service import rag_service

router = APIRouter(prefix="/api/v1", tags=["Chatbot"])

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Percakapan RAG Chatbot Cerdas Meubel Le' Koyo",
    description="Menerima pertanyaan pelanggan, melakukan filtering guardrail, pencarian ChromaDB, dan sintesis jawaban terverifikasi."
)
def chat_endpoint(
    req: ChatRequest,
    _auth: bool = Depends(verify_internal_auth),
    _rate_limit: None = Depends(verify_rate_limit),
):
    return rag_service.process_chat(req)
