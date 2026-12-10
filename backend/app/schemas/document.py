from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentStatus(StrEnum):
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class PageContent(BaseModel):
    """Text extracted from an individual PDF page."""

    page_number: int
    text: str


class DocumentResponse(BaseModel):
    """Public document metadata returned by the API."""

    id: UUID
    filename: str
    content_type: str
    file_size: int
    page_count: int
    status: DocumentStatus
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
