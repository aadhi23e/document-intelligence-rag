import logging
from dataclasses import dataclass
from threading import RLock
from typing import TypedDict

from google import genai
from google.genai import types
from pydantic import SecretStr

from app.core.config import Settings

logger = logging.getLogger(__name__)


class GenerationNotConfiguredError(Exception):
    """Raised when Gemini is not configured."""


class GenerationError(Exception):
    """Raised when the generation provider fails."""


class ProviderConfigurationError(Exception):
    """Raised when Gemini credentials or model configuration are invalid."""


@dataclass(frozen=True)
class GenerationResult:
    answer: str
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    finish_reason: str | None = None


class ProviderStatus(TypedDict):
    """Safe provider configuration information."""

    provider: str
    configured: bool
    model_name: str


class GeminiGenerationService:
    """Generate answers using Google's Gemini API."""

    def __init__(self, settings: Settings) -> None:
        self.max_output_tokens = settings.gemini_max_output_tokens
        self._lock = RLock()
        self._api_key: SecretStr | None = None
        self._client: genai.Client | None = None
        self._model_name = settings.gemini_model_name

        configured_key = settings.gemini_api_key

        if configured_key and configured_key.get_secret_value().strip():
            self.configure(
                api_key=configured_key.get_secret_value(),
                model_name=self._model_name,
                validate=False,
            )

    @property
    def model_name(self) -> str:
        with self._lock:
            return self._model_name

    def get_status(self) -> ProviderStatus:
        """Return safe provider configuration information."""

        with self._lock:
            return {
                "provider": "google",
                "configured": self._client is not None,
                "model_name": self._model_name,
            }

    def configure(
        self,
        api_key: str,
        model_name: str,
        *,
        validate: bool = True,
    ) -> None:
        """Validate and atomically activate Gemini configuration."""

        normalized_key = api_key.strip()
        normalized_model = model_name.strip()

        if not normalized_key:
            raise ProviderConfigurationError("An API key is required.")

        if not normalized_model:
            raise ProviderConfigurationError("A Gemini model is required.")

        try:
            candidate_client = genai.Client(api_key=normalized_key)

            if validate:
                # Verify both the API key and model access before activation.
                candidate_client.models.get(model=normalized_model)

        except Exception as exc:
            logger.warning(
                "gemini_configuration_validation_failed error_type=%s",
                type(exc).__name__,
            )
            raise ProviderConfigurationError(
                "Gemini configuration could not be verified. "
                "Check your API key and model name."
            ) from exc

        with self._lock:
            self._api_key = SecretStr(normalized_key)
            self._client = candidate_client
            self._model_name = normalized_model

        logger.info(
            "gemini_configuration_updated model=%s",
            normalized_model,
        )

    def remove_api_key(self) -> None:
        """Disable Gemini generation and clear the in-memory key."""

        with self._lock:
            self._api_key = None
            self._client = None

        logger.info("gemini_configuration_removed")

    def generate(self, prompt: str) -> GenerationResult:
        """Generate an answer and capture available provider metadata."""

        with self._lock:
            client = self._client
            model_name = self._model_name

        if client is None:
            raise GenerationNotConfiguredError("Gemini API key is not configured.")

        logger.info("generation_started model=%s", model_name)

        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=self.max_output_tokens,
                ),
            )

            answer = response.text

            if not answer or not answer.strip():
                raise GenerationError(
                    "The generation provider returned an empty response."
                )

            answer = answer.strip()

            usage = response.usage_metadata

            input_tokens = usage.prompt_token_count if usage is not None else None
            output_tokens = usage.candidates_token_count if usage is not None else None
            total_tokens = usage.total_token_count if usage is not None else None

            finish_reason = None

            if response.candidates:
                candidate = response.candidates[0]
                if candidate.finish_reason is not None:
                    finish_reason = str(candidate.finish_reason)

            logger.info(
                "generation_completed model=%s input_tokens=%s output_tokens=%s",
                model_name,
                input_tokens,
                output_tokens,
            )

            return GenerationResult(
                answer=answer,
                provider="google",
                model=model_name,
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
                model_name,
                type(exc).__name__,
            )
            raise GenerationError("The answer generation provider failed.") from exc
