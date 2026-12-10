
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=20)
    document_id: UUID | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class ChatCitation(BaseModel):
    source_id: str
    document_id: UUID
    filename: str
    page_number: int = Field(ge=1)
    chunk_id: str
    similarity: float
    excerpt: str


class ChatSource(BaseModel):
    """A retrieved source and its usage in the generated answer."""

    source_id: str
    document_id: UUID
    filename: str
    page_number: int = Field(ge=1)
    chunk_id: str
    similarity: float
    excerpt: str
    used_in_context: bool
    cited_in_answer: bool


class TokenUsage(BaseModel):
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class RetrievalMetadata(BaseModel):
    requested_top_k: int
    retrieved_count: int
    relevant_count: int
    context_count: int
    cited_count: int
    similarity_threshold: float
    embedding_model: str


class GenerationMetadata(BaseModel):
    provider: str
    model: str
    status: Literal["completed", "skipped_insufficient_evidence"]
    prompt_version: str
    finish_reason: str | None = None
    token_usage: TokenUsage


class PerformanceMetadata(BaseModel):
    retrieval_duration_ms: float
    generation_duration_ms: float | None = None
    total_duration_ms: float


class GroundingMetadata(BaseModel):
    has_relevant_context: bool
    has_citations: bool
    insufficient_evidence: bool


class ChatMetadata(BaseModel):
    retrieval: RetrievalMetadata
    generation: GenerationMetadata
    performance: PerformanceMetadata
    grounding: GroundingMetadata


class ChatResponse(BaseModel):
    request_id: str | None = None
    query: str
    answer: str
    citations: list[ChatCitation]
    sources: list[ChatSource]
    retrieved_count: int
    metadata: ChatMetadata
