import os
import time
import logging
from typing import Optional, List, Dict, Any
from app.config import get_settings
from app.core.prompts import SYSTEM_PROMPT, FALLBACK_RATE_LIMIT_RESPONSE

settings = get_settings()
logger = logging.getLogger("ai_service.gemini")

class GeminiService:
    """
    LLM Client with 3-level automatic fallback mechanism:
    1. Primary: Google Gemini model (gemini-flash-lite-latest)
    2. Fallback Secondary: Groq API (openai/gpt-oss-120b via native httpx)
    3. Grounded Safety Net: Direct Rule-based FAQ synthesis (0 downtime & zero hallucination)
    """
    def __init__(self):
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model
        self.fallback_model_name = settings.gemini_fallback_model
        self.timeout_seconds = settings.gemini_timeout_seconds
        self.fallback_timeout_seconds = settings.gemini_fallback_timeout_seconds
        self.groq_api_key = settings.groq_api_key
        self.groq_model = settings.groq_model
        self.groq_timeout_seconds = settings.groq_timeout_seconds
        self._client = None
        self._client_initialized = False
        self._cooldown_until = 0.0
        self._cooldown_seconds = 60.0

    def _init_client(self):
        if not self._client_initialized:
            if self.api_key:
                try:
                    from google import genai
                    self._client = genai.Client(api_key=self.api_key)
                    self._client_initialized = True
                    logger.info("Google Gemini client initialized successfully.")
                except Exception as e:
                    logger.warning(f"Failed to configure Gemini client: {e}")
            else:
                logger.warning("GEMINI_API_KEY is not set. Secondary LLM / Rule-based synthesis will be used.")

    def _call_groq(self, prompt: str) -> Optional[str]:
        """
        Level 2 Fallback: Groq LLM completion via native httpx (OpenAI-compatible).
        """
        if not self.groq_api_key:
            return None
        import httpx
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt[:4000]},
            ],
            "temperature": 0.2,
            "max_tokens": 1536,
        }
        with httpx.Client(timeout=self.groq_timeout_seconds) as client:
            res = client.post(url, headers=headers, json=payload)
            res.raise_for_status()
            data = res.json()
            choices = data.get("choices", [])
            if choices and "message" in choices[0] and "content" in choices[0]["message"]:
                return choices[0]["message"]["content"].strip()
        return None

    def generate_chat_response(
        self,
        prompt: str,
        retrieved_sources: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Generates completion across 3 resilience levels:
        Level 1: Primary Gemini model with strict timeout.
        Level 2: Secondary Groq model (openai/gpt-oss-120b) or fallback Gemini.
        Level 3: Direct grounded FAQ retrieval synthesis (Deterministic & Zero Hallucination).
        """
        now = time.time()
        deadline = time.monotonic() + settings.llm_total_budget_seconds

        def remaining() -> float:
            return deadline - time.monotonic()

        # Circuit breaker: if Gemini quota exhausted recently, try Groq before falling back to Level 3 FAQ
        if now < self._cooldown_until:
            if self.groq_api_key and remaining() > 0:
                try:
                    groq_resp = self._call_groq(prompt)
                    if groq_resp:
                        return groq_resp
                except Exception as e_groq:
                    logger.warning(f"Groq fallback during Gemini cooldown failed: {e_groq}")

            if retrieved_sources and len(retrieved_sources) > 0:
                top_source = retrieved_sources[0]
                answer = top_source.get("jawaban", "")
                topik = top_source.get("topik", "")
                return f"Berdasarkan informasi resmi Meubel Le' Koyo mengenai {topik}:\n\n{answer}"
            return FALLBACK_RATE_LIMIT_RESPONSE

        self._init_client()

        # Level 1: Primary Gemini Model
        if self._client_initialized and remaining() > 0:
            try:
                try:
                    from google.genai import types
                    config = types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        temperature=0.2,
                        max_output_tokens=512,
                    )
                except ImportError:
                    config = {
                        "system_instruction": SYSTEM_PROMPT,
                        "temperature": 0.2,
                        "max_output_tokens": 512,
                    }
                response = self._client.models.generate_content(
                    model=self.model_name,
                    contents=prompt[:4000],
                    config=config,
                )

                if response and response.text:
                    return response.text.strip()

            except Exception as e:
                err_str = str(e).lower()
                if "429" in err_str or "quota" in err_str or "resourceexhausted" in type(e).__name__.lower():
                    self._cooldown_until = time.time() + self._cooldown_seconds
                    logger.warning(
                        f"Quota exceeded on Gemini Primary ({self.model_name}). Circuit breaker activated for {self._cooldown_seconds}s."
                    )
                else:
                    logger.warning(
                        f"Gemini Primary ({self.model_name}) failed: {e}. Attempting Level 2 fallback model."
                    )

        # Level 2: Secondary Fallback (Groq first, then secondary Gemini if configured)
        if self.groq_api_key and remaining() > 0:
            try:
                groq_resp = self._call_groq(prompt)
                if groq_resp:
                    return groq_resp
            except Exception as e_groq:
                logger.warning(f"Groq Fallback ({self.groq_model}) failed: {e_groq}.")

        if self._client_initialized and self.fallback_model_name and remaining() > 0:
            try:
                try:
                    from google.genai import types
                    config = types.GenerateContentConfig(
                        system_instruction=SYSTEM_PROMPT,
                        temperature=0.2,
                        max_output_tokens=512,
                    )
                except ImportError:
                    config = {
                        "system_instruction": SYSTEM_PROMPT,
                        "temperature": 0.2,
                        "max_output_tokens": 512,
                    }
                fallback_response = self._client.models.generate_content(
                    model=self.fallback_model_name,
                    contents=prompt[:4000],
                    config=config,
                )
                if fallback_response and fallback_response.text:
                    return fallback_response.text.strip()
            except Exception as err2:
                err_str = str(err2).lower()
                if "429" in err_str or "quota" in err_str or "resourceexhausted" in type(err2).__name__.lower():
                    self._cooldown_until = time.time() + self._cooldown_seconds
                logger.warning(
                    f"Gemini Fallback ({self.fallback_model_name}) failed: {err2}. Falling back to Level 3 Grounded FAQ Synthesis."
                )

        # Level 3 Fallback: Direct grounded FAQ retrieval synthesis (Deterministic & Zero Hallucination)
        if retrieved_sources and len(retrieved_sources) > 0:
            top_source = retrieved_sources[0]
            answer = top_source.get("jawaban", "")
            topik = top_source.get("topik", "")
            return (
                f"Oke Mas/Mbak! Berdasarkan informasi database kami tentang {topik}:\n\n"
                f"{answer}\n\n"
                f"Kalau masih ada yang kurang jelas atau butuh detil lebih lanjut soal harga, estimasi, atau pemesanan, "
                f"langsung hubungi Pak Nanang Suryadi aja via WhatsApp. Beliau siap konsultasi gratis dan bantu Anda dengan sebaik-baiknya. 😊"
            )

        return FALLBACK_RATE_LIMIT_RESPONSE

# Singleton instance
gemini_service = GeminiService()
