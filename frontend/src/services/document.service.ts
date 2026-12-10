import { api } from './api'
import type { DocumentResponse, PageContent } from '@/types/document'

export const documentService = {
  list(): Promise<DocumentResponse[]> {
    return api.get<DocumentResponse[]>('/documents')
  },

  upload(file: File): Promise<DocumentResponse> {
    const formData = new FormData()
    formData.append('file', file)

    return api.upload<DocumentResponse>(
      '/documents/upload',
      formData,
    )
  },

  getPages(documentId: string): Promise<PageContent[]> {
    return api.get<PageContent[]>(
      `/documents/${documentId}/pages`,
    )
  },

  delete(documentId: string): Promise<void> {
    return api.delete<void>(`/documents/${documentId}`)
  },
}