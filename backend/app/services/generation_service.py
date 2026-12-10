
import logging
from dataclasses import dataclass

from google import genai
from google.genai import types

from app.core.config import Settings

logger = logging.getLogger(__name__)


class GenerationNotConfiguredError(Exception):
    """Raised when Gemini is not configured."""


class GenerationError(Exception):
    """Raised when the generation provider fails."""


@dataclass(frozen=True)
class GenerationResult:
    answer: str
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    finish_reason: str | None = None


class GeminiGenerationService:
    """Generate answers using Google's Gemini API."""

    def __init__(self, settings: Settings) -> None:
        self.model_name = settings.gemini_model_name
        self.max_output_tokens = settings.gemini_max_output_tokens

        api_key = settings.gemini_api_key

        if api_key is None or not api_key.get_secret_value():
            self.client = None
        else:
            self.client = genai.Client(
                api_key=api_key.get_secret_value()
            )

    def generate(self, prompt: str) -> GenerationResult:
        """Generate an answer and capture available provider metadata."""

        if self.client is None:
            raise GenerationNotConfiguredError(
                "Gemini API key is not configured."
            )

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

            if not answer:
                raise GenerationError(
                    "The generation provider returned an empty response."
                )

            usage = response.usage_metadata

            input_tokens = (
                usage.prompt_token_count if usage is not None else None
            )
            output_tokens = (
                usage.candidates_token_count if usage is not None else None
            )
            total_tokens = (
                usage.total_token_count if usage is not None else None
            )

            finish_reason = None

            if response.candidates:
                candidate = response.candidates[0]
                if candidate.finish_reason is not None:
                    finish_reason = str(candidate.finish_reason)

            logger.info(
                "generation_completed model=%s "
                "input_tokens=%s output_tokens=%s",
                self.model_name,
                input_tokens,
                output_tokens,
            )

            return GenerationResult(
                answer=answer,
                provider="google",
                model=self.model_name,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens,
                finish_reason=finish_reason,
            )

        except GenerationError:
            raise

        except Exception as exc:
            logger.exception(
                "generation_failed model=%s error_type=%s",
                self.model_name,
                type(exc).__name__,
            )
            raise GenerationError(
                "The answer generation provider failed."
            ) from exc
