export interface ChatRequest {
  query: string
  top_k: number
  document_id: string | null
}

export interface ChatCitation {
  source_id: string
  document_id: string
  filename: string
  page_number: number
  chunk_id: string
  similarity: number
  excerpt: string
}

export interface ChatSource {
  source_id: string
  document_id: string
  filename: string
  page_number: number
  chunk_id: string
  similarity: number
  excerpt: string
  used_in_context: boolean
  cited_in_answer: boolean
}

export interface TokenUsage {
  input_tokens: number | null
  output_tokens: number | null
  total_tokens: number | null
}

export interface RetrievalMetadata {
  requested_top_k: number
  retrieved_count: number
  relevant_count: number
  context_count: number
  cited_count: number
  similarity_threshold: number
  embedding_model: string
}

export interface GenerationMetadata {
  provider: string
  model: string
  status: 'completed' | 'skipped_insufficient_evidence'
  prompt_version: string
  finish_reason: string | null
  token_usage: TokenUsage
}

export interface PerformanceMetadata {
  retrieval_duration_ms: number
  generation_duration_ms: number | null
  total_duration_ms: number
}

export interface GroundingMetadata {
  has_relevant_context: boolean
  has_citations: boolean
  insufficient_evidence: boolean
}

export interface ChatMetadata {
  retrieval: RetrievalMetadata
  generation: GenerationMetadata
  performance: PerformanceMetadata
  grounding: GroundingMetadata
}

export interface ChatResponse {
  request_id: string | null
  query: string
  answer: string
  citations: ChatCitation[]
  sources: ChatSource[]
  retrieved_count: number
  metadata: ChatMetadata
}