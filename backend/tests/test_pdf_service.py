import pymupdf
import pytest

from app.core.exceptions import AppException
from app.services.pdf_service import extract_pdf_text


def create_pdf(text: str = "Hello from page one.") -> bytes:
    """Generate a small PDF for testing."""

    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), text)

    content = document.tobytes()
    document.close()

    return content


def test_extract_pdf_text_preserves_page_numbers() -> None:
    document = pymupdf.open()

    first_page = document.new_page()
    first_page.insert_text((72, 72), "First page")

    second_page = document.new_page()
    second_page.insert_text((72, 72), "Second page")

    content = document.tobytes()
    document.close()

    pages = extract_pdf_text(content)

    assert len(pages) == 2
    assert pages[0].page_number == 1
    assert "First page" in pages[0].text
    assert pages[1].page_number == 2
    assert "Second page" in pages[1].text


def test_invalid_pdf_raises_application_exception() -> None:
    with pytest.raises(AppException) as exc_info:
        extract_pdf_text(b"This is not a PDF")

    assert exc_info.value.code == "INVALID_PDF"
    assert exc_info.value.status_code == 422


def test_empty_pdf_raises_application_exception() -> None:
    with pytest.raises(AppException) as exc_info:
        extract_pdf_text(b"")

    assert exc_info.value.code == "INVALID_PDF"
