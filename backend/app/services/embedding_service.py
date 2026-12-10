import logging
from time import perf_counter
from typing import cast

import torch
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Generate text embeddings using Sentence Transformers."""

    def __init__(
        self,
        model_name: str,
        device: str = "auto",
        batch_size: int = 16,
    ) -> None:
        if device not in {"auto", "cuda", "cpu"}:
            raise ValueError("Device must be auto, cuda, or cpu.")

        if batch_size <= 0:
            raise ValueError("Batch size must be greater than zero.")

        self.model_name = model_name
        self.device = device
        self.batch_size = batch_size

        self._model: SentenceTransformer | None = None
        self._resolved_device: str | None = None

    def _resolve_device(self) -> str:
        """Select the appropriate inference device."""

        if self.device == "auto":
            return "cuda" if torch.cuda.is_available() else "cpu"

        if self.device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError(
                "CUDA was requested, but no CUDA-compatible GPU is available."
            )

        return self.device

    def _get_model(self) -> SentenceTransformer:
        """Load the embedding model only when first needed."""

        if self._model is None:
            self._resolved_device = self._resolve_device()

            logger.info(
                "embedding_model_loading model=%s device=%s",
                self.model_name,
                self._resolved_device,
            )

            start_time = perf_counter()

            self._model = SentenceTransformer(
                self.model_name,
                device=self._resolved_device,
            )

            duration_ms = (perf_counter() - start_time) * 1000

            logger.info(
                "embedding_model_loaded model=%s device=%s duration_ms=%.2f",
                self.model_name,
                self._resolved_device,
                duration_ms,
            )

        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Convert text into normalized embedding vectors."""

        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Embedding input cannot contain empty text.")

        model = self._get_model()

        logger.info(
            "embedding_generation_started model=%s text_count=%s device=%s",
            self.model_name,
            len(texts),
            self._resolved_device,
        )

        start_time = perf_counter()

        embeddings = model.encode(
            texts,
            batch_size=self.batch_size,
            show_progress_bar=False,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        duration_ms = (perf_counter() - start_time) * 1000

        vectors = cast(list[list[float]], embeddings.tolist())

        logger.info(
            "embedding_generation_completed model=%s vector_count=%s "
            "dimensions=%s duration_ms=%.2f",
            self.model_name,
            len(vectors),
            len(vectors[0]) if vectors else 0,
            duration_ms,
        )

        return vectors
