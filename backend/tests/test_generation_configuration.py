from unittest.mock import Mock

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.services.generation_service import (
    GenerationError,
    GenerationNotConfiguredError,
    GenerationResult,
    GeminiGenerationService,
)


def create_fake_response(text: str) -> Mock:
    response = Mock()
    response.text = text
    response.usage_metadata = None
    response.candidates = []
    return response


def create_service(monkeypatch, response: Mock) -> tuple[GeminiGenerationService, Mock]:
    fake_client = Mock()
    fake_client.models.generate_content.return_value = response

    monkeypatch.setattr(
        "app.services.generation_service.genai.Client",
        lambda **kwargs: fake_client,
    )

    settings = Settings(
        gemini_api_key=SecretStr("test-api-key"),
    )

    return GeminiGenerationService(settings), fake_client


def test_generation_rejects_missing_api_key() -> None:
    service = GeminiGenerationService(Settings(gemini_api_key=None))

    with pytest.raises(GenerationNotConfiguredError):
        service.generate("Test prompt")


def test_generation_returns_provider_response(monkeypatch) -> None:
    service, fake_client = create_service(
        monkeypatch,
        create_fake_response("This is a generated answer."),
    )

    result = service.generate("Test prompt")

    assert isinstance(result, GenerationResult)
    assert result.answer == "This is a generated answer."
    assert result.provider == "google"
    assert result.model == service.model_name

    fake_client.models.generate_content.assert_called_once()


def test_generation_rejects_empty_provider_response(monkeypatch) -> None:
    service, _ = create_service(
        monkeypatch,
        create_fake_response("   "),
    )

    with pytest.raises(GenerationError):
        service.generate("Test prompt")


def test_generation_wraps_provider_errors(monkeypatch) -> None:
    fake_client = Mock()
    fake_client.models.generate_content.side_effect = RuntimeError(
        "Provider unavailable",
    )

    monkeypatch.setattr(
        "app.services.generation_service.genai.Client",
        lambda **kwargs: fake_client,
    )

    service = GeminiGenerationService(
        Settings(
            gemini_api_key=SecretStr("test-api-key"),
        ),
    )

    with pytest.raises(GenerationError):
        service.generate("Test prompt")
