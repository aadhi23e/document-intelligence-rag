from uuid import uuid4

import pytest

from app.schemas.document import PageContent
from app.services.chunking_service import chunk_document


def test_chunk_document_preserves_page_numbers() -> None:
    document_id = uuid4()

    pages = [
        PageContent(page_number=1, text="one two three four five"),
        PageContent(page_number=2, text="six seven eight"),
    ]

    chunks = chunk_document(
        document_id=document_id,
        pages=pages,
        chunk_size_words=3,
        chunk_overlap_words=1,
    )

    assert len(chunks) == 3

    assert chunks[0].page_number == 1
    assert chunks[1].page_number == 1
    assert chunks[2].page_number == 2

    assert chunks[0].text == "one two three"
    assert chunks[1].text == "three four five"


def test_chunk_document_preserves_overlap() -> None:
    document_id = uuid4()

    pages = [
        PageContent(
            page_number=1,
            text="one two three four five six",
        )
    ]

    chunks = chunk_document(
        document_id=document_id,
        pages=pages,
        chunk_size_words=4,
        chunk_overlap_words=2,
    )

    assert len(chunks) == 2
    assert chunks[0].text == "one two three four"
    assert chunks[1].text == "three four five six"


def test_chunk_document_skips_empty_pages() -> None:
    chunks = chunk_document(
        document_id=uuid4(),
        pages=[
            PageContent(page_number=1, text=""),
            PageContent(page_number=2, text="   "),
        ],
    )

    assert chunks == []


def test_chunk_document_rejects_invalid_chunk_size() -> None:
    with pytest.raises(ValueError, match="greater than zero"):
        chunk_document(
            document_id=uuid4(),
            pages=[],
            chunk_size_words=0,
        )


def test_chunk_document_rejects_invalid_overlap() -> None:
    with pytest.raises(ValueError, match="smaller than chunk size"):
        chunk_document(
            document_id=uuid4(),
            pages=[],
            chunk_size_words=10,
            chunk_overlap_words=10,
        )


def test_chunk_document_generates_unique_ids() -> None:
    document_id = uuid4()

    chunks = chunk_document(
        document_id=document_id,
        pages=[
            PageContent(
                page_number=1,
                text="one two three four five six",
            )
        ],
        chunk_size_words=3,
        chunk_overlap_words=1,
    )

    chunk_ids = [chunk.chunk_id for chunk in chunks]

    assert len(chunk_ids) == len(set(chunk_ids))
    assert all(chunk.document_id == document_id for chunk in chunks)
