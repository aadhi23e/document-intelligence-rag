
import { api } from './api'
import type {
  ProviderConfigurationRequest,
  ProviderStatus,
} from '@/types/provider'

export const providerService = {
  getStatus(): Promise<ProviderStatus> {
    return api.get<ProviderStatus>('/provider')
  },

  configure(
    payload: ProviderConfigurationRequest,
  ): Promise<ProviderStatus> {
    return api.put<ProviderStatus>('/provider', payload)
  },

  remove(): Promise<void> {
    return api.delete<void>('/provider')
  },
}
