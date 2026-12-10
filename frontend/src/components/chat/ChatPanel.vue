
<script setup lang="ts">
import { ref, nextTick } from 'vue'
import { chatService } from '@/services/chat.service'
import type { ChatMetadata, ChatCitation } from '@/types/chat'
import type { DocumentResponse } from '@/types/document'
import CitationList from './CitationList.vue'
import MetadataPanel from './MetadataPanel.vue'

interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  citations?: ChatCitation[]
  metadata?: ChatMetadata
}

const props = defineProps<{
  documents: DocumentResponse[]
  selectedDocumentId: string | null
}>()

const messages = ref<ChatMessage[]>([])
const query = ref('')
const topK = ref(5)
const sending = ref(false)
const error = ref('')
const messageContainer = ref<HTMLElement | null>(null)

function isNearBottom(): boolean {
  const container = messageContainer.value

  if (!container) return true

  const distanceFromBottom =
    container.scrollHeight - container.scrollTop - container.clientHeight

  return distanceFromBottom < 300
}

async function scrollToBottom(shouldScroll: boolean) {
  if (!shouldScroll) return

  await nextTick()

  const container = messageContainer.value

  if (container) {
    container.scrollTop = container.scrollHeight
  }
}

async function sendMessage() {
  const question = query.value.trim()

  if (!question || sending.value) return

  const shouldScroll = isNearBottom()

  error.value = ''

  messages.value.push({
    id: Date.now(),
    role: 'user',
    content: question,
  })

  query.value = ''
  sending.value = true

  await scrollToBottom(shouldScroll)

  try {
    const response = await chatService.sendMessage({
      query: question,
      top_k: topK.value,
      document_id: props.selectedDocumentId,
    })

    messages.value.push({
      id: Date.now() + 1,
      role: 'assistant',
      content: response.answer,
      citations: response.citations,
      metadata: response.metadata,
    })
  } catch (err) {
    error.value =
      err instanceof Error ? err.message : 'Unable to generate an answer.'
  } finally {
    sending.value = false
    await scrollToBottom(shouldScroll)
  }
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    void sendMessage()
  }
}

function clearConversation() {
  messages.value = []
  error.value = ''
}
</script>

<template>
  <section class="chat-workspace">
    <header class="chat-header">
      <div>
        <p class="eyebrow">AI ASSISTANT</p>
        <h2>Ask your documents</h2>
        <p class="muted">
          Ask questions and get answers grounded in your uploaded PDFs.
        </p>
      </div>

      <button
        class="button button-ghost"
        :disabled="messages.length === 0 || sending"
        @click="clearConversation"
      >
        Clear chat
      </button>
    </header>

    <div ref="messageContainer" class="message-container">
      <div v-if="messages.length === 0" class="chat-empty">
        <div class="chat-empty-icon">✳</div>
        <h3>What would you like to understand?</h3>
        <p>
          Ask a question about your documents. Answers will include
          supporting sources when available.
        </p>

        <div class="suggestion-list">
          <button @click="query = 'Summarize the main ideas'">
            Summarize the main ideas
          </button>
          <button @click="query = 'Find important definitions'">
            Find important definitions
          </button>
          <button @click="query = 'Compare key concepts'">
            Compare key concepts
          </button>
        </div>
      </div>

      <article
        v-for="message in messages"
        :key="message.id"
        class="message"
        :class="`message-${message.role}`"
      >
        <div class="message-label">
          {{ message.role === 'user' ? 'YOU' : 'DOCUMENT AI' }}
        </div>

        <div class="message-content">{{ message.content }}</div>

        <CitationList
          v-if="message.citations?.length"
          :citations="message.citations"
        />

        <MetadataPanel
          v-if="message.metadata"
          :metadata="message.metadata"
        />
      </article>

      <div v-if="sending" class="message message-assistant">
        <div class="message-label">DOCUMENT AI</div>
        <div class="typing-indicator">
          <span></span><span></span><span></span>
          <small>Searching documents and generating an answer...</small>
        </div>
      </div>
    </div>

    <div v-if="error" class="error-banner chat-error">
      {{ error }}
    </div>

    <form class="composer" @submit.prevent="sendMessage">
      <div class="composer-options">
        <label for="top-k">Sources to retrieve</label>
        <select id="top-k" v-model.number="topK" :disabled="sending">
          <option :value="3">3 sources</option>
          <option :value="5">5 sources</option>
          <option :value="10">10 sources</option>
          <option :value="15">15 sources</option>
          <option :value="20">20 sources</option>
        </select>

        <span class="filter-indicator">
          {{
            selectedDocumentId
              ? 'Searching selected document'
              : 'Searching all documents'
          }}
        </span>
      </div>

      <div class="composer-input">
        <textarea
          v-model="query"
          rows="2"
          maxlength="4000"
          placeholder="Ask a question about your documents..."
          :disabled="sending"
          @keydown="handleKeydown"
        ></textarea>

        <button
          type="submit"
          class="send-button"
          :disabled="!query.trim() || sending"
          aria-label="Send message"
        >
          {{ sending ? '…' : '↑' }}
        </button>
      </div>

      <p class="composer-hint">
        Enter to send · Shift + Enter for a new line
      </p>
    </form>
  </section>
</template>
