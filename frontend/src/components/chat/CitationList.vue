<script setup lang="ts">
import { ref } from 'vue'
import type { ChatCitation } from '@/types/chat'

defineProps<{
  citations: ChatCitation[]
}>()

const expandedSource = ref<string | null>(null)

function toggleSource(sourceId: string) {
  expandedSource.value =
    expandedSource.value === sourceId ? null : sourceId
}

function percentage(value: number): string {
  return `${(value * 100).toFixed(1)}%`
}
</script>

<template>
  <section v-if="citations.length" class="citation-section">
    <div class="citation-heading">
      <span class="eyebrow">SOURCES</span>
      <span class="count-pill">{{ citations.length }}</span>
    </div>

    <article
      v-for="citation in citations"
      :key="citation.source_id"
      class="citation-card"
    >
      <button
        class="citation-toggle"
        @click="toggleSource(citation.source_id)"
      >
        <span class="source-number">{{ citation.source_id }}</span>

        <span class="citation-info">
          <strong>{{ citation.filename }}</strong>
          <small>
            Page {{ citation.page_number }} ·
            Similarity {{ percentage(citation.similarity) }}
          </small>
        </span>

        <span class="citation-chevron">
          {{ expandedSource === citation.source_id ? '−' : '+' }}
        </span>
      </button>

      <div
        v-if="expandedSource === citation.source_id"
        class="citation-excerpt"
      >
        {{ citation.excerpt }}
      </div>
    </article>
  </section>
</template>