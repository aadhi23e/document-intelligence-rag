<script setup lang="ts">
import { ref } from 'vue'
import { documentService } from '@/services/document.service'
import type { DocumentResponse } from '@/types/document'

const emit = defineEmits<{
  uploaded: [document: DocumentResponse]
}>()

const selectedFile = ref<File | null>(null)
const uploading = ref(false)
const error = ref('')

function handleFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0] ?? null

  error.value = ''
  selectedFile.value = null

  if (!file) return

  if (file.type !== 'application/pdf') {
    error.value = 'Please select a PDF file.'
    target.value = ''
    return
  }

  selectedFile.value = file
}

async function uploadFile() {
  if (!selectedFile.value || uploading.value) return

  uploading.value = true
  error.value = ''

  try {
    const uploadedDocument = await documentService.upload(selectedFile.value)

    emit('uploaded', uploadedDocument)
    selectedFile.value = null

    const input = window.document.querySelector<HTMLInputElement>(
      '#document-file',
    )

    if (input) input.value = ''
  } catch (err) {
    error.value =
      err instanceof Error ? err.message : 'Document upload failed.'
  } finally {
    uploading.value = false
  }
}
</script>

<template>
  <section class="panel">
    <div class="section-heading">
      <div>
        <p class="eyebrow">KNOWLEDGE BASE</p>
        <h2>Add a document</h2>
        <p class="muted">Upload a PDF to make its contents searchable.</p>
      </div>
      <span class="icon-tile">＋</span>
    </div>

    <label
      for="document-file"
      class="upload-zone"
      :class="{ 'upload-zone-active': selectedFile }"
    >
      <span class="upload-icon">↑</span>

      <strong>
        {{ selectedFile ? selectedFile.name : 'Choose a PDF file' }}
      </strong>

      <span class="muted">
        {{ selectedFile ? 'Ready to upload' : 'PDF documents only' }}
      </span>

      <input
        id="document-file"
        type="file"
        accept="application/pdf,.pdf"
        class="sr-only"
        :disabled="uploading"
        @change="handleFileChange"
      />
    </label>

    <p v-if="error" class="error-message">{{ error }}</p>

    <button
      class="button button-primary upload-button"
      :disabled="!selectedFile || uploading"
      @click="uploadFile"
    >
      <span v-if="uploading" class="spinner"></span>
      {{ uploading ? 'Processing document...' : 'Upload document' }}
    </button>
  </section>
</template>