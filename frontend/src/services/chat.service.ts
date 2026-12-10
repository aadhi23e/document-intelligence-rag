import { api } from './api'
import type { ChatRequest, ChatResponse } from '@/types/chat'

export const chatService = {
  sendMessage(payload: ChatRequest): Promise<ChatResponse> {
    return api.post<ChatResponse>('/chat', payload)
  },
}