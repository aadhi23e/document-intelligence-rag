
<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ApiError } from '@/services/api'
import { providerService } from '@/services/provider.service'
import type { ProviderStatus } from '@/types/provider'

const status = ref<ProviderStatus | null>(null)
const apiKey = ref('')
const modelName = ref('gemini-2.5-flash')

const loading = ref(true)
const saving = ref(false)
const removing = ref(false)
const error = ref('')
const success = ref('')

async function loadStatus() {
  loading.value = true
  error.value = ''

  try {
    status.value = await providerService.getStatus()

    if (status.value.model_name) {
      modelName.value = status.value.model_name
    }
  } catch (err) {
    error.value =
      err instanceof Error
        ? err.message
        : 'Unable to load provider settings.'
  } finally {
    loading.value = false
  }
}

async function saveConfiguration() {
  error.value = ''
  success.value = ''

  if (!apiKey.value.trim()) {
    error.value = 'Enter your Gemini API key.'
    return
  }

  if (!modelName.value.trim()) {
    error.value = 'Enter a Gemini model name.'
    return
  }

  saving.value = true

  try {
    status.value = await providerService.configure({
      api_key: apiKey.value.trim(),
      model_name: modelName.value.trim(),
    })

    apiKey.value = ''
    success.value = 'Gemini configuration verified and saved.'
  } catch (err) {
    error.value =
      err instanceof ApiError
        ? err.message
        : 'Unable to configure Gemini.'
  } finally {
    saving.value = false
  }
}

async function removeConfiguration() {
  const confirmed = window.confirm(
    'Remove the saved Gemini API key? Chat generation will stop until you configure it again.',
  )

  if (!confirmed) return

  error.value = ''
  success.value = ''
  removing.value = true

  try {
    await providerService.remove()

    status.value = {
      provider: 'google',
      configured: false,
      model_name: modelName.value,
    }

    apiKey.value = ''
    success.value = 'Gemini API key removed.'
  } catch (err) {
    error.value =
      err instanceof Error
        ? err.message
        : 'Unable to remove the API key.'
  } finally {
    removing.value = false
  }
}

onMounted(loadStatus)
</script>

<template>
  <div class="settings-page">
    <section class="settings-heading">
      <p class="eyebrow">APPLICATION SETTINGS</p>
      <h1>Provider configuration</h1>
      <p>
        Configure the Google Gemini model used to generate answers from
        your documents.
      </p>
    </section>

    <section class="settings-card">
      <div class="settings-card-heading">
        <div class="provider-icon">G</div>
        <div>
          <h2>Google Gemini</h2>
          <p class="muted">Answer generation provider</p>
        </div>

        <span
          v-if="status"
          class="provider-status"
          :class="status.configured ? 'provider-status-active' : 'provider-status-inactive'"
        >
          <span class="status-dot"></span>
          {{ status.configured ? 'Configured' : 'Not configured' }}
        </span>
      </div>

      <div v-if="loading" class="settings-loading">
        <span class="spinner"></span>
        Loading provider settings...
      </div>

      <template v-else>
        <div class="settings-form">
          <div class="form-field">
            <label for="gemini-api-key">Gemini API key</label>
            <input
              id="gemini-api-key"
              v-model="apiKey"
              type="password"
              autocomplete="new-password"
              placeholder="Enter your Gemini API key"
              :disabled="saving || removing"
            />
            <small>
              Your key is sent to the backend and is never returned to
              the browser or stored in browser storage.
            </small>
          </div>

          <div class="form-field">
            <label for="gemini-model">Gemini model</label>
            <input
              id="gemini-model"
              v-model="modelName"
              type="text"
              placeholder="gemini-2.5-flash"
              :disabled="saving || removing"
            />
            <small>
              Enter a Gemini model ID available to your API key.
              Example: gemini-2.5-flash.
            </small>
          </div>

          <div v-if="status?.configured" class="configured-model">
            <span>Currently active model</span>
            <strong>{{ status.model_name }}</strong>
          </div>

          <div v-if="error" class="error-banner">
            {{ error }}
          </div>

          <div v-if="success" class="success-banner">
            {{ success }}
          </div>

          <div class="settings-actions">
            <button
              class="button button-primary"
              :disabled="saving || removing"
              @click="saveConfiguration"
            >
              <span v-if="saving" class="spinner"></span>
              {{ saving ? 'Verifying...' : 'Save configuration' }}
            </button>

            <button
              v-if="status?.configured"
              class="button button-danger"
              :disabled="saving || removing"
              @click="removeConfiguration"
            >
              {{ removing ? 'Removing...' : 'Remove API key' }}
            </button>
          </div>
        </div>
      </template>
    </section>

    <section class="settings-card setup-card">
      <p class="eyebrow">GETTING STARTED</p>
      <h2>How to get a Gemini API key</h2>
      <ol>
        <li>
          Open
          <a
            href="https://aistudio.google.com/apikey"
            target="_blank"
            rel="noopener noreferrer"
          >
            Google AI Studio
          </a>.
        </li>
        <li>Sign in with your Google account.</li>
        <li>Create an API key.</li>
        <li>Paste the key above and select your Gemini model.</li>
        <li>Save the configuration to verify it.</li>
      </ol>
      <p class="muted">
        Gemini API usage may be subject to quotas, rate limits, and
        charges depending on your Google account and plan.
      </p>
    </section>

    <section class="privacy-note">
      <strong>Credential and data handling</strong>
      <p>
        The API key is held in backend memory for this application
        instance. It is not persisted to the database or browser
        storage. It must be entered again after a backend restart
        unless configured through the backend environment.
      </p>
      <p>
        Questions and retrieved document excerpts are sent to Google
        Gemini when an answer is generated. Avoid uploading documents
        unless you are comfortable with this processing.
      </p>
    </section>
  </div>
</template>
