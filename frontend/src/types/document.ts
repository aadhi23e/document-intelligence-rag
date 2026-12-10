export type DocumentStatus = 'processing' | 'completed' | 'failed'

export interface DocumentResponse {
  id: string
  filename: string
  content_type: string
  file_size: number
  page_count: number
  status: DocumentStatus
  created_at: string
}

export interface PageContent {
  page_number: number
  text: string
}