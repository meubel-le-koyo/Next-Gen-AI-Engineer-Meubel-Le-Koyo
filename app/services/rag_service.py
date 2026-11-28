import time
import urllib.parse
from typing import List, Dict, Any
from app.config import get_settings
from app.schemas.chat import ChatRequest, ChatResponse, SourceDocument, WhatsAppAction
from app.core.prompts import OUT_OF_SCOPE_RESPONSE, format_rag_prompt
from app.services.cache_service import faq_cache
from app.services.guardrail_service import guardrail_service
from app.services.vector_store import vector_store
from app.services.gemini_service import gemini_service

settings = get_settings()

class RAGService:
    """
    Core RAG Pipeline Coordinator:
    - Step 1: Local Cache Lookup (< 50ms)
    - Step 2: Intent Classification & Guardrail Filtering
    - Step 3: ChromaDB Semantic Knowledge Retrieval
    - Step 4: Grounded LLM Response Generation (Gemini + fallback)
    - Step 5: WhatsApp Owner Action Link Construction
    """

    def process_chat(self, req: ChatRequest) -> ChatResponse:
        start_time = time.perf_counter()
        query = req.message.strip()

        # Step 1: Local Cache Lookup
        cached_result = faq_cache.get(query)
        if cached_result:
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            return ChatResponse(
                reply=cached_result["reply"],
                intent=cached_result["intent"],
                is_out_of_scope=cached_result["is_out_of_scope"],
                sources=cached_result["sources"],
                whatsapp_action=WhatsAppAction(**cached_result["whatsapp_action"]),
                cached=True,
                latency_ms=latency_ms
            )

        # Step 2: Guardrail & Intent Classification
        intent, is_out_of_scope = guardrail_service.classify_intent(query)

        if is_out_of_scope:
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            response_data = {
                "reply": OUT_OF_SCOPE_RESPONSE,
                "intent": "out_of_scope",
                "is_out_of_scope": True,
                "sources": [],
                "whatsapp_action": {
                    "recommended": False,
                    "phone": None,
                    "url": None
                }
            }
            faq_cache.set(query, response_data)
            return ChatResponse(
                reply=response_data["reply"],
                intent=response_data["intent"],
                is_out_of_scope=True,
                sources=[],
                whatsapp_action=WhatsAppAction(**response_data["whatsapp_action"]),
                cached=False,
                latency_ms=latency_ms
            )

        # Step 3: Knowledge Retrieval from ChromaDB
        retrieved_raw = vector_store.search(query, top_k=settings.similarity_top_k)

        # Filter by similarity threshold
        filtered_sources = [
            doc for doc in retrieved_raw
            if doc.get("score", 0.0) >= settings.similarity_threshold
        ]

        # Assemble context string
        context_parts = []
        source_docs: List[SourceDocument] = []
        for doc in filtered_sources:
            context_parts.append(
                f"[Dokumen {doc['id_faq']} - {doc['topik']}]\nPertanyaan: {doc['pertanyaan']}\nJawaban: {doc['jawaban']}"
            )
            source_docs.append(SourceDocument(
                id_faq=doc["id_faq"],
                topik=doc["topik"],
                score=doc["score"]
            ))

        context_str = "\n\n".join(context_parts)

        # Step 4: Prompt Construction & LLM Generation
        prompt = format_rag_prompt(query, context_str)
        history_dicts = [{"role": m.role, "content": m.content} for m in req.history[-6:]]
        reply = gemini_service.generate_chat_response(
            prompt=prompt,
            retrieved_sources=filtered_sources,
            chat_history=history_dicts
        )

        # Step 5: WhatsApp Action Link Generation
        # Recommend WA if intent is custom_order, sistem_tabung, or high-value inquiry
        recommend_wa = intent in ["custom_order", "sistem_tabung"] or any(
            w in query.lower() for w in ["pesan", "order", "beli", "dp", "survey", "harga"]
        )

        wa_url = None
        if recommend_wa and settings.owner_whatsapp_number:
            encoded_text = urllib.parse.quote(
                f"Halo {settings.owner_name}, saya tertarik menanyakan seputar: '{query}'."
            )
            wa_url = f"https://wa.me/{settings.owner_whatsapp_number}?text={encoded_text}"

        whatsapp_action = WhatsAppAction(
            recommended=recommend_wa,
            phone=settings.owner_whatsapp_number if recommend_wa else None,
            url=wa_url
        )

        latency_ms = int((time.perf_counter() - start_time) * 1000)

        # Cache the valid result
        faq_cache.set(query, {
            "reply": reply,
            "intent": intent,
            "is_out_of_scope": False,
            "sources": source_docs,
            "whatsapp_action": whatsapp_action.dict()
        })

        return ChatResponse(
            reply=reply,
            intent=intent,
            is_out_of_scope=False,
            sources=source_docs,
            whatsapp_action=whatsapp_action,
            cached=False,
            latency_ms=latency_ms
        )

# Singleton instance
rag_service = RAGService()
