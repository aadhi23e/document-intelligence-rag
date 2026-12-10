from unittest.mock import Mock

import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.services.generation_service import (
    GeminiGenerationService,
    GenerationError,
    GenerationNotConfiguredError,
)


def test_generation_rejects_missing_api_key() -> None:
    settings = Settings(gemini_api_key=None)
    service = GeminiGenerationService(settings)

    with pytest.raises(GenerationNotConfiguredError):
        service.generate("Test prompt")


def test_generation_returns_provider_response(monkeypatch) -> None:
    fake_response = Mock()
    fake_response.text = "This is a generated answer."

    fake_client = Mock()
    fake_client.models.generate_content.return_value = fake_response

    monkeypatch.setattr(
        "app.services.generation_service.genai.Client",
        lambda **kwargs: fake_client,
    )

    settings = Settings(
        gemini_api_key=SecretStr("test-api-key"),
    )

    service = GeminiGenerationService(settings)

    answer = service.generate("Test prompt")

    assert answer == "This is a generated answer."

    fake_client.models.generate_content.assert_called_once()


def test_generation_rejects_empty_provider_response(monkeypatch) -> None:
    fake_response = Mock()
    fake_response.text = "   "

    fake_client = Mock()
    fake_client.models.generate_content.return_value = fake_response

    monkeypatch.setattr(
        "app.services.generation_service.genai.Client",
        lambda **kwargs: fake_client,
    )

    settings = Settings(
        gemini_api_key=SecretStr("test-api-key"),
    )

    service = GeminiGenerationService(settings)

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

    settings = Settings(
        gemini_api_key=SecretStr("test-api-key"),
    )

    service = GeminiGenerationService(settings)

    with pytest.raises(GenerationError):
        service.generate("Test prompt")


# from unittest.mock import MagicMock, patch

# import pytest
# from pydantic import SecretStr

# from app.core.config import Settings
# from app.services.generation_service import (
#     GenerationError,
#     GenerationNotConfiguredError,
#     GeminiGenerationService,
# )


# def test_generation_returns_model_text() -> None:
#     settings = Settings(
#         gemini_api_key=SecretStr("test-api-key"),
#     )

#     mock_client = MagicMock()
#     mock_client.models.generate_content.return_value.text = "This is a test answer."

#     with patch(
#         "app.services.generation_service.genai.Client",
#         return_value=mock_client,
#     ):
#         service = GeminiGenerationService(settings)
#         answer = service.generate("Test prompt")

#     assert answer == "This is a test answer."
#     mock_client.models.generate_content.assert_called_once()


# def test_generation_fails_without_api_key() -> None:
#     settings = Settings(gemini_api_key=None)
#     service = GeminiGenerationService(settings)

#     with pytest.raises(GenerationNotConfiguredError):
#         service.generate("Test prompt")


# def test_generation_wraps_provider_errors() -> None:
#     settings = Settings(
#         gemini_api_key=SecretStr("test-api-key"),
#     )

#     mock_client = MagicMock()
#     mock_client.models.generate_content.side_effect = RuntimeError(
#         "Provider unavailable"
#     )

#     with patch(
#         "app.services.generation_service.genai.Client",
#         return_value=mock_client,
#     ):
#         service = GeminiGenerationService(settings)

#     with pytest.raises(GenerationError):
#         service.generate("Test prompt")
