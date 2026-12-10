import logging

from google import genai
from google.genai import types

from app.core.config import Settings

logger = logging.getLogger(__name__)


class GenerationNotConfiguredError(Exception):
    """Raised when Gemini credentials are not configured."""


class GenerationError(Exception):
    """Raised when Gemini generation fails."""


class GeminiGenerationService:
    def __init__(self, settings: Settings) -> None:
        self.model_name = settings.gemini_model_name
        self.max_output_tokens = settings.gemini_max_output_tokens

        api_key = (
            settings.gemini_api_key.get_secret_value()
            if settings.gemini_api_key is not None
            else None
        )

        self.client: genai.Client | None = (
            genai.Client(api_key=api_key) if api_key else None
        )

    def generate(self, prompt: str) -> str:
        if self.client is None:
            raise GenerationNotConfiguredError("Gemini API key is not configured.")

        logger.info(
            "generation_started model=%s",
            self.model_name,
        )

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=self.max_output_tokens,
                ),
            )

            answer = response.text

            if not answer or not answer.strip():
                raise GenerationError("Gemini returned an empty response.")

            logger.info(
                "generation_completed model=%s",
                self.model_name,
            )

            return answer.strip()

        except GenerationError:
            raise
        except Exception as exc:
            logger.error(
                "generation_failed model=%s error_type=%s",
                self.model_name,
                type(exc).__name__,
            )
            raise GenerationError(
                "The answer generation provider could not complete the request."
            ) from exc
