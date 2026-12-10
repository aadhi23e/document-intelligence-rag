import logging
from uuid import UUID

from app.schemas.chunk import DocumentChunk
from app.schemas.document import PageContent

logger = logging.getLogger(__name__)


def chunk_document(
    document_id: UUID,
    pages: list[PageContent],
    chunk_size_words: int = 500,
    chunk_overlap_words: int = 75,
) -> list[DocumentChunk]:
    """Split extracted document pages into overlapping text chunks."""

    if chunk_size_words <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if chunk_overlap_words < 0:
        raise ValueError("Chunk overlap cannot be negative.")

    if chunk_overlap_words >= chunk_size_words:
        raise ValueError("Chunk overlap must be smaller than chunk size.")

    logger.info(
        "document_chunking_started document_id=%s page_count=%s "
        "chunk_size=%s overlap=%s",
        document_id,
        len(pages),
        chunk_size_words,
        chunk_overlap_words,
    )

    chunks: list[DocumentChunk] = []
    chunk_index = 0

    step = chunk_size_words - chunk_overlap_words

    for page in pages:
        words = page.text.split()

        if not words:
            continue

        start = 0

        while start < len(words):
            end = min(start + chunk_size_words, len(words))

            chunk_text = " ".join(words[start:end])

            chunks.append(
                DocumentChunk(
                    chunk_id=f"{document_id}:{chunk_index}",
                    document_id=document_id,
                    chunk_index=chunk_index,
                    page_number=page.page_number,
                    text=chunk_text,
                )
            )

            chunk_index += 1

            if end == len(words):
                break

            start += step

    logger.info(
        "document_chunking_completed document_id=%s chunk_count=%s",
        document_id,
        len(chunks),
    )

    return chunks
