
export interface ProviderStatus {
  provider: 'google'
  configured: boolean
  model_name: string
}

export interface ProviderConfigurationRequest {
  api_key: string
  model_name: string
}
