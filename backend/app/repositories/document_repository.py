import sqlite3
from pathlib import Path
from uuid import UUID

from app.schemas.document import (
    DocumentResponse,
    PageContent,
)


class DocumentRepository:
    """Handles persistent document metadata and extracted page text."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def initialize(self) -> None:
        """Create the database tables if they do not exist."""

        self.database_path.parent.mkdir(parents=True, exist_ok=True)

        with sqlite3.connect(self.database_path) as connection:
            connection.execute("PRAGMA foreign_keys = ON")

            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    content_type TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    page_count INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS document_pages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    document_id TEXT NOT NULL,
                    page_number INTEGER NOT NULL,
                    text TEXT NOT NULL,

                    FOREIGN KEY (document_id)
                        REFERENCES documents(id)
                        ON DELETE CASCADE,

                    UNIQUE (document_id, page_number)
                );

                CREATE INDEX IF NOT EXISTS
                    idx_document_pages_document_id
                ON document_pages(document_id);
                """
            )

    def create(
        self,
        document: DocumentResponse,
        pages: list[PageContent],
    ) -> None:
        """Persist document metadata and its extracted pages."""

        with sqlite3.connect(self.database_path) as connection:
            connection.execute("PRAGMA foreign_keys = ON")

            connection.execute(
                """
                INSERT INTO documents (
                    id, filename, content_type, file_size,
                    page_count, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(document.id),
                    document.filename,
                    document.content_type,
                    document.file_size,
                    document.page_count,
                    document.status.value,
                    document.created_at.isoformat(),
                ),
            )

            connection.executemany(
                """
                INSERT INTO document_pages (
                    document_id, page_number, text
                )
                VALUES (?, ?, ?)
                """,
                [
                    (
                        str(document.id),
                        page.page_number,
                        page.text,
                    )
                    for page in pages
                ],
            )

    def list_all(self) -> list[DocumentResponse]:
        """Return all stored document metadata."""

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT *
                FROM documents
                ORDER BY created_at DESC
                """
            ).fetchall()

        return [DocumentResponse.model_validate(dict(row)) for row in rows]

    def get(self, document_id: UUID) -> DocumentResponse | None:
        """Find a document by its identifier."""

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            row = connection.execute(
                "SELECT * FROM documents WHERE id = ?",
                (str(document_id),),
            ).fetchone()

        if row is None:
            return None

        return DocumentResponse.model_validate(dict(row))

    def get_pages(self, document_id: UUID) -> list[PageContent]:
        """Return extracted page text for a document."""

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT page_number, text
                FROM document_pages
                WHERE document_id = ?
                ORDER BY page_number
                """,
                (str(document_id),),
            ).fetchall()

        return [PageContent.model_validate(dict(row)) for row in rows]

    def delete(self, document_id: UUID) -> bool:
        """Delete a document and its associated page records."""

        with sqlite3.connect(self.database_path) as connection:
            connection.execute("PRAGMA foreign_keys = ON")

            cursor = connection.execute(
                "DELETE FROM documents WHERE id = ?",
                (str(document_id),),
            )

        return cursor.rowcount > 0
