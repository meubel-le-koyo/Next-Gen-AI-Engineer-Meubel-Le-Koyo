import os
import logging
from typing import Optional, List, Dict, Any
from app.config import get_settings
from app.core.prompts import SYSTEM_PROMPT, FALLBACK_RATE_LIMIT_RESPONSE

settings = get_settings()
logger = logging.getLogger("ai_service.gemini")

class GeminiService:
    """
    Google Gemini LLM Client with automatic fallback mechanisms:
    1. Primary Gemini model (gemini-1.5-flash)
    2. Fallback model (gemini-1.5-pro)
    3. Direct Rule-based FAQ synthesis (0 downtime during rate-limits)
    """
    def __init__(self):
        self.api_key = settings.gemini_api_key
        self.model_name = settings.gemini_model
        self.fallback_model_name = settings.gemini_fallback_model
        self._client_initialized = False

    def _init_client(self):
        if not self._client_initialized:
            if self.api_key:
                try:
                    import google.generativeai as genai
                    genai.configure(api_key=self.api_key)
                    self._client_initialized = True
                    logger.info("Google Gemini client initialized successfully.")
                except Exception as e:
                    logger.warning(f"Failed to configure Gemini client: {e}")
            else:
                logger.warning("GEMINI_API_KEY is not set. Rule-based synthesis will be used.")

    def generate_chat_response(
        self,
        prompt: str,
        retrieved_sources: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> str:
        """
        Generates completion. If rate limit or offline, gracefully falls back to source FAQ.
        """
        self._init_client()

        if self._client_initialized:
            try:
                import google.generativeai as genai
                model = genai.GenerativeModel(
                    model_name=self.model_name,
                    system_instruction=SYSTEM_PROMPT,
                    generation_config={
                        "temperature": 0.2, # Low temp for factual grounding
                        "max_output_tokens": 512,
                    }
                )

                # ponytail: prompt trimming to 4000 chars for token conservation
                safe_prompt = prompt[:4000]
                response = model.generate_content(safe_prompt)

                if response and response.text:
                    return response.text.strip()

            except Exception as e:
                logger.error(f"Gemini Primary ({self.model_name}) error: {e}. Attempting fallback.")
                try:
                    import google.generativeai as genai
                    fallback_model = genai.GenerativeModel(
                        model_name=self.fallback_model_name,
                        system_instruction=SYSTEM_PROMPT,
                        generation_config={"temperature": 0.2, "max_output_tokens": 512}
                    )
                    fallback_response = fallback_model.generate_content(prompt[:4000])
                    if fallback_response and fallback_response.text:
                        return fallback_response.text.strip()
                except Exception as err2:
                    logger.error(f"Gemini Fallback ({self.fallback_model_name}) error: {err2}.")

        # Level 3 Fallback: Direct grounded FAQ retrieval synthesis (Deterministic & Zero Hallucination)
        if retrieved_sources and len(retrieved_sources) > 0:
            top_source = retrieved_sources[0]
            answer = top_source.get("jawaban", "")
            topik = top_source.get("topik", "")
            return f"Berdasarkan informasi resmi Meubel Le' Koyo mengenai {topik}:\n\n{answer}"

        return FALLBACK_RATE_LIMIT_RESPONSE

# Singleton instance
gemini_service = GeminiService()
