<script setup lang="ts">
import { ref } from 'vue'
import type { ChatMetadata } from '@/types/chat'

defineProps<{
  metadata: ChatMetadata
}>()

const expanded = ref(false)

function duration(value: number | null): string {
  return value === null ? '—' : `${value.toFixed(0)} ms`
}
</script>

<template>
  <section class="metadata-panel">
    <button class="metadata-toggle" @click="expanded = !expanded">
      <span>Response diagnostics</span>
      <span>{{ expanded ? '−' : '+' }}</span>
    </button>

    <div v-if="expanded" class="metadata-content">
      <div class="metadata-group">
        <h4>Retrieval</h4>
        <div class="metadata-grid">
          <div>
            <small>Retrieved</small>
            <strong>{{ metadata.retrieval.retrieved_count }}</strong>
          </div>
          <div>
            <small>Relevant</small>
            <strong>{{ metadata.retrieval.relevant_count }}</strong>
          </div>
          <div>
            <small>Context</small>
            <strong>{{ metadata.retrieval.context_count }}</strong>
          </div>
          <div>
            <small>Cited</small>
            <strong>{{ metadata.retrieval.cited_count }}</strong>
          </div>
        </div>
        <p class="metadata-note">
          Embedding model: {{ metadata.retrieval.embedding_model }}
        </p>
      </div>

      <div class="metadata-group">
        <h4>Generation</h4>
        <p>{{ metadata.generation.provider }} · {{ metadata.generation.model }}</p>
        <p>Status: {{ metadata.generation.status }}</p>
        <p>Prompt: {{ metadata.generation.prompt_version }}</p>
        <p>
          Tokens:
          {{ metadata.generation.token_usage.total_tokens ?? '—' }}
        </p>
      </div>

      <div class="metadata-group">
        <h4>Performance</h4>
        <p>
          Retrieval:
          {{ duration(metadata.performance.retrieval_duration_ms) }}
        </p>
        <p>
          Generation:
          {{ duration(metadata.performance.generation_duration_ms) }}
        </p>
        <p>
          Total:
          {{ duration(metadata.performance.total_duration_ms) }}
        </p>
      </div>

      <div class="metadata-group">
        <h4>Grounding</h4>
        <p>
          Relevant context:
          {{ metadata.grounding.has_relevant_context ? 'Yes' : 'No' }}
        </p>
        <p>
          Citations:
          {{ metadata.grounding.has_citations ? 'Yes' : 'No' }}
        </p>
        <p>
          Insufficient evidence:
          {{ metadata.grounding.insufficient_evidence ? 'Yes' : 'No' }}
        </p>
      </div>
    </div>
  </section>
</template>