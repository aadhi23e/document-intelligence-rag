import pymupdf

from app.core.exceptions import AppException
from app.schemas.document import PageContent


def extract_pdf_text(file_content: bytes) -> list[PageContent]:
    """Extract PDF text while preserving original page numbers."""

    try:
        with pymupdf.open(
            stream=file_content,
            filetype="pdf",
        ) as pdf:
            if pdf.is_encrypted:
                raise AppException(
                    "Password-protected PDFs are not supported.",
                    code="ENCRYPTED_PDF",
                    status_code=422,
                )

            if pdf.page_count == 0:
                raise AppException(
                    "The uploaded PDF contains no pages.",
                    code="EMPTY_PDF",
                    status_code=422,
                )

            return [
                PageContent(
                    page_number=page_number,
                    text=page.get_text().strip(),
                )
                for page_number, page in enumerate(pdf, start=1)
            ]

    except AppException:
        raise

    except (pymupdf.FileDataError, pymupdf.EmptyFileError) as exc:
        raise AppException(
            "The uploaded file is not a valid PDF.",
            code="INVALID_PDF",
            status_code=422,
        ) from exc
