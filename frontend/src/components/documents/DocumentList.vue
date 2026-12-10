<script setup lang="ts">
import type { DocumentResponse } from '@/types/document'

defineProps<{
  documents: DocumentResponse[]
  selectedDocumentId: string | null
  deletingId: string | null
}>()

const emit = defineEmits<{
  select: [documentId: string | null]
  remove: [documentId: string]
}>()

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
</script>

<template>
  <section class="panel document-panel">
    <div class="section-heading">
      <div>
        <p class="eyebrow">YOUR LIBRARY</p>
        <h2>Documents</h2>
      </div>
      <span class="count-pill">{{ documents.length }}</span>
    </div>

    <button
      class="document-filter"
      :class="{ 'document-filter-active': selectedDocumentId === null }"
      @click="emit('select', null)"
    >
      <span class="document-symbol">▦</span>
      <span>All documents</span>
      <span class="filter-hint">Search all</span>
    </button>

    <div v-if="documents.length === 0" class="empty-state compact">
      <span class="empty-icon">▤</span>
      <p>No documents yet.</p>
      <span class="muted">Upload a PDF to get started.</span>
    </div>

    <div v-else class="document-items">
      <div
        v-for="document in documents"
        :key="document.id"
        class="document-item"
        :class="{
          'document-item-active': selectedDocumentId === document.id,
        }"
      >
        <button
          class="document-main"
          @click="emit('select', document.id)"
        >
          <span class="pdf-icon">PDF</span>

          <span class="document-details">
            <strong>{{ document.filename }}</strong>
            <small>
              {{ document.page_count }} pages ·
              {{ formatSize(document.file_size) }}
            </small>
            <small class="status-text" :class="`status-${document.status}`">
              {{ document.status }}
            </small>
          </span>
        </button>

        <button
          class="icon-button delete-button"
          :disabled="deletingId === document.id"
          :aria-label="`Delete ${document.filename}`"
          title="Delete document"
          @click="emit('remove', document.id)"
        >
          {{ deletingId === document.id ? '…' : '×' }}
        </button>
      </div>
    </div>
  </section>
</template>