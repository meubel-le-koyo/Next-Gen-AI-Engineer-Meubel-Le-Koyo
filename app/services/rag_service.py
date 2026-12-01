import time
import urllib.parse
from typing import List, Dict, Any
from app.config import get_settings
from app.schemas.chat import ChatRequest, ChatResponse, SourceDocument, WhatsAppAction
from app.core.prompts import (
    OUT_OF_SCOPE_RESPONSE,
    GREETING_RESPONSE,
    PRICE_UNAVAILABLE_RESPONSE,
    format_rag_prompt,
)
from app.services.cache_service import faq_cache
from app.services.guardrail_service import guardrail_service
from app.services.intent_classifier import svm_classifier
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

        # Step 2: Guardrail & Intent Classification (Fase 3 Routing)
        # 2a. Check if user is greeting (halo, hai, etc)
        if guardrail_service.is_greeting(query):
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            response_data = {
                "reply": GREETING_RESPONSE,
                "intent": "greeting",
                "is_out_of_scope": False,
                "sources": [],
                "whatsapp_action": {
                    "recommended": False,
                    "phone": None,
                    "url": None
                }
            }
            faq_cache.set(query, response_data)
            return ChatResponse(
                reply=GREETING_RESPONSE,
                intent="greeting",
                is_out_of_scope=False,
                sources=[],
                whatsapp_action=WhatsAppAction(**response_data["whatsapp_action"]),
                cached=False,
                latency_ms=latency_ms
            )

        # 2b. First line defense: Hard Guardrail check for clear out-of-scope patterns
        hard_out_of_scope = guardrail_service.is_hard_out_of_scope(query)
        if hard_out_of_scope:
            intent = "out_of_scope"
            is_out_of_scope = True
        elif guardrail_service.is_contact_question(query):
            # Owner contact / store info questions stay in scope even if the SVM leans out_of_scope.
            intent = "tanya_produk"
            is_out_of_scope = False
        else:
            # 2c. ML Intent Classification (SVM LinearSVC with character n-grams)
            try:
                predicted_intent, confidence = svm_classifier.predict(query)
                # 2d. Check confidence threshold
                if confidence >= settings.intent_confidence_threshold:
                    intent = predicted_intent
                    is_out_of_scope = (intent == "out_of_scope")
                else:
                    # Low confidence fallback: fallback to rule-based guardrail
                    intent, is_out_of_scope = guardrail_service.classify_intent(query)
            except Exception:
                # Fallback to rule-based classification if model fails
                intent, is_out_of_scope = guardrail_service.classify_intent(query)

        if is_out_of_scope and not hard_out_of_scope:
            # Soft out-of-scope: keep the label, but let the LLM answer in context
            # (a hard-guarded topic already returned the canned reply below).
            soft_out_of_scope = True
            intent = "out_of_scope"
        else:
            soft_out_of_scope = False

        if is_out_of_scope and not soft_out_of_scope:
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

        # Filter by similarity threshold and reject unrelated sources for price questions.
        filtered_sources = [
            doc for doc in retrieved_raw
            if doc.get("score", 0.0) >= settings.similarity_threshold
        ]
        lower_query = query.lower()
        is_price_query = any(word in lower_query for word in ("harga", "biaya", "nominal", "berapa rupiah"))
        if is_price_query:
            price_terms = ("harga", "biaya", "nominal", "rupiah", "juta", "nego", "negosiasi")
            filtered_sources = [
                doc for doc in filtered_sources
                if any(term in " ".join((
                    doc.get("topik", ""),
                    doc.get("pertanyaan", ""),
                    doc.get("jawaban", ""),
                )).lower() for term in price_terms)
            ]

        # Price query without a price-relevant FAQ must not be answered from unrelated context.
        if is_price_query and not filtered_sources:
            response_data = {
                "reply": PRICE_UNAVAILABLE_RESPONSE,
                "intent": intent,
                "is_out_of_scope": False,
                "sources": [],
                "whatsapp_action": {
                    "recommended": True,
                    "phone": settings.owner_whatsapp_number,
                    "url": None,
                },
            }
            if settings.owner_whatsapp_number:
                encoded_text = urllib.parse.quote(
                    f"Halo {settings.owner_name}, saya ingin menanyakan harga: '{query}'."
                )
                response_data["whatsapp_action"]["url"] = (
                    f"https://wa.me/{settings.owner_whatsapp_number}?text={encoded_text}"
                )
            faq_cache.set(query, response_data)
            latency_ms = int((time.perf_counter() - start_time) * 1000)
            return ChatResponse(
                reply=response_data["reply"],
                intent=intent,
                is_out_of_scope=False,
                sources=[],
                whatsapp_action=WhatsAppAction(**response_data["whatsapp_action"]),
                cached=False,
                latency_ms=latency_ms,
            )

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

        # Step 4: Prompt Construction & LLM Generation (with intent-specific prompt template & chat history)
        history_dicts = [{"role": m.role, "content": m.content} for m in req.history[-6:]]
        prompt = format_rag_prompt(query, context_str, intent=intent, chat_history=history_dicts)
        reply = gemini_service.generate_chat_response(
            prompt=prompt,
            retrieved_sources=filtered_sources,
            chat_history=history_dicts
        )

        # Step 5: WhatsApp Action Link Generation
        # Recommend WA if intent is custom_order, sistem_tabung, or high-value inquiry
        recommend_wa = (
            intent in ["custom_order", "sistem_tabung"]
            or guardrail_service.is_contact_question(query)
            or any(
                w in query.lower() for w in ["pesan", "order", "beli", "dp", "survey", "harga"]
            )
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
            "whatsapp_action": whatsapp_action.model_dump()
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
