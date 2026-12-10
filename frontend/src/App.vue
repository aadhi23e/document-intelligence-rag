
<script setup lang="ts">
import { onMounted, ref, computed } from 'vue'
import DocumentUpload from '@/components/documents/DocumentUpload.vue'
import DocumentList from '@/components/documents/DocumentList.vue'
import ChatPanel from '@/components/chat/ChatPanel.vue'
import ProviderSettings from '@/components/settings/ProviderSettings.vue'
import { documentService } from '@/services/document.service'
import type { DocumentResponse } from '@/types/document'

type WorkspaceView = 'documents' | 'settings'

const currentView = ref<WorkspaceView>('documents')
const documents = ref<DocumentResponse[]>([])
const selectedDocumentId = ref<string | null>(null)

const loadingDocuments = ref(true)
const deletingId = ref<string | null>(null)
const pageError = ref('')

const selectedDocument = computed(() =>
  documents.value.find(
    (document) => document.id === selectedDocumentId.value,
  ),
)

async function loadDocuments() {
  loadingDocuments.value = true
  pageError.value = ''

  try {
    documents.value = await documentService.list()
  } catch (err) {
    pageError.value =
      err instanceof Error ? err.message : 'Unable to load documents.'
  } finally {
    loadingDocuments.value = false
  }
}

function handleUploaded(document: DocumentResponse) {
  documents.value = [
    document,
    ...documents.value.filter((item) => item.id !== document.id),
  ]

  selectedDocumentId.value = document.id
}

function selectDocument(documentId: string | null) {
  selectedDocumentId.value = documentId
}

async function deleteDocument(documentId: string) {
  const document = documents.value.find((item) => item.id === documentId)

  if (!document) return

  const confirmed = window.confirm(
    `Delete "${document.filename}"? This will remove it from your document library.`,
  )

  if (!confirmed) return

  deletingId.value = documentId
  pageError.value = ''

  try {
    await documentService.delete(documentId)

    documents.value = documents.value.filter(
      (item) => item.id !== documentId,
    )

    if (selectedDocumentId.value === documentId) {
      selectedDocumentId.value = null
    }
  } catch (err) {
    pageError.value =
      err instanceof Error ? err.message : 'Unable to delete document.'
  } finally {
    deletingId.value = null
  }
}

onMounted(loadDocuments)
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <div class="brand">
        <div class="brand-mark">D</div>
        <div>
          <h1>DOC INTEL</h1>
          <span>DOCUMENT INTELLIGENCE</span>
        </div>
      </div>

      <div class="sidebar-section">
        <p class="sidebar-label">WORKSPACE</p>

        <button
          class="sidebar-link"
          :class="{ 'sidebar-link-active': currentView === 'documents' }"
          @click="currentView = 'documents'"
        >
          <span>▦</span>
          <span>Document workspace</span>
        </button>

        <p class="sidebar-label settings-nav-label">CONFIGURATION</p>

        <button
          class="sidebar-link"
          :class="{ 'sidebar-link-active': currentView === 'settings' }"
          @click="currentView = 'settings'"
        >
          <span>⚙</span>
          <span>Provider settings</span>
        </button>
      </div>

      <div class="sidebar-bottom">
        <div class="connection-status">
          <span class="status-dot"></span>
          <div>
            <strong>API workspace</strong>
            <small>Backend connection is checked when loading data.</small>
          </div>
        </div>

        <div class="sidebar-version">
          <span>DOCUMENT INTELLIGENCE RAG</span>
          <strong>v0.2.0</strong>
        </div>
      </div>
    </aside>

    <main class="main-content">
      <header class="topbar">
        <div>
          <span class="breadcrumb">Workspace</span>
          <span class="breadcrumb-separator">/</span>
          <strong>
            {{ currentView === 'documents' ? 'Documents' : 'Settings' }}
          </strong>
        </div>

        <div class="topbar-right">
          <span class="version-pill">VERSION 0.2.0</span>
        </div>
      </header>

      <div v-if="currentView === 'documents'" class="workspace-content">
        <section class="welcome-section">
          <div>
            <p class="eyebrow">DOCUMENT INTELLIGENCE</p>
            <h1>Understand your documents.</h1>
            <p>
              Upload knowledge, ask questions, and explore answers with
              supporting evidence.
            </p>
          </div>

          <div class="welcome-decoration">✳</div>
        </section>

        <div v-if="pageError" class="error-banner">
          {{ pageError }}
          <button class="text-button" @click="loadDocuments">
            Retry
          </button>
        </div>

        <div class="workspace-grid">
          <aside class="library-column">
            <DocumentUpload @uploaded="handleUploaded" />

            <section v-if="loadingDocuments" class="panel loading-panel">
              <span class="spinner"></span>
              <span>Loading documents...</span>
            </section>

            <DocumentList
              v-else
              :documents="documents"
              :selected-document-id="selectedDocumentId"
              :deleting-id="deletingId"
              @select="selectDocument"
              @remove="deleteDocument"
            />
          </aside>

          <section class="chat-column">
            <div class="active-filter">
              <span class="filter-dot"></span>
              <span v-if="selectedDocument">
                Filtering by:
                <strong>{{ selectedDocument.filename }}</strong>
              </span>
              <span v-else>
                Searching across
                <strong>all documents</strong>
              </span>

              <button
                v-if="selectedDocumentId"
                class="text-button"
                @click="selectedDocumentId = null"
              >
                Clear filter
              </button>
            </div>

            <ChatPanel
              :documents="documents"
              :selected-document-id="selectedDocumentId"
            />
          </section>
        </div>
      </div>

      <div v-else class="settings-content">
        <ProviderSettings />
      </div>
    </main>
  </div>
</template>
