from unittest.mock import MagicMock

import pytest

from app.services.embedding_service import EmbeddingService


def test_embedding_service_returns_empty_list_without_loading_model() -> None:
    service = EmbeddingService(
        model_name="test-model",
    )

    assert service.embed_texts([]) == []
    assert service._model is None


def test_embedding_service_generates_embeddings(monkeypatch) -> None:
    fake_model = MagicMock()

    fake_model.encode.return_value.tolist.return_value = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    def fake_sentence_transformer(
        model_name: str,
        device: str,
    ) -> MagicMock:
        assert model_name == "test-model"
        assert device in {"cuda", "cpu"}

        return fake_model

    monkeypatch.setattr(
        "app.services.embedding_service.SentenceTransformer",
        fake_sentence_transformer,
    )

    service = EmbeddingService(
        model_name="test-model",
        device="auto",
        batch_size=8,
    )

    vectors = service.embed_texts(["First document", "Second document"])

    assert len(vectors) == 2
    assert len(vectors[0]) == 3

    fake_model.encode.assert_called_once_with(
        ["First document", "Second document"],
        batch_size=8,
        show_progress_bar=False,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )


def test_embedding_service_rejects_empty_text() -> None:
    service = EmbeddingService(model_name="test-model")

    with pytest.raises(ValueError, match="empty text"):
        service.embed_texts(["valid text", "  "])


def test_embedding_service_rejects_invalid_batch_size() -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        EmbeddingService(
            model_name="test-model",
            batch_size=0,
        )


def test_embedding_service_rejects_invalid_device() -> None:
    with pytest.raises(ValueError, match="Device must be"):
        EmbeddingService(
            model_name="test-model",
            device="invalid",
        )
