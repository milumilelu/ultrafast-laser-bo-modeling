/** Ultrafast Laser Agent adapter. The agent is an enhancement layer; its absence must not block Topic2 flows. */

import { config } from '../config'
import { request } from './client'
import type {
  AgentChatResponse,
  AgentSession,
  EquipmentProfile,
  EquipmentProfileBase,
  EquipmentProfileCreate,
  EquipmentProfileCreated,
  MachineBoundsResponse,
} from './types'

export interface AgentChatPayload {
  session_id?: string | null
  message: string
  mode: string
  stream: boolean
}

export interface LlmConfig {
  provider: string | null
  model: string | null
  api_base: string | null
  api_key_env: string | null
  api_key_available: boolean
}

export interface LlmProviderInfo {
  providers: { name: string; models: string[]; api_base: string }[]
}

export interface LlmTestResult {
  configured: boolean
  provider: string | null
  model: string | null
  api_key_available: boolean
  external_call_performed: boolean
  valid: boolean
  message: string | null
}

export const agentApi = {
  health(): Promise<{ status: string; api_version: string }> {
    return request(config.agentApiUrl, 'GET', '/health')
  },

  llmConfig(): Promise<LlmConfig> {
    return request(config.agentApiUrl, 'GET', '/llm/config')
  },

  llmProviders(): Promise<LlmProviderInfo> {
    return request(config.agentApiUrl, 'GET', '/llm/providers')
  },

  saveLlmConfig(payload: {
    provider: string
    model: string
    api_base?: string | null
    api_key_env?: string | null
  }): Promise<{ saved: boolean; provider: string; model: string }> {
    return request(config.agentApiUrl, 'POST', '/llm/config', payload)
  },

  saveLlmApiKey(apiKey: string): Promise<{
    saved: boolean
    encryption: string
    api_key_available: boolean
  }> {
    return request(config.agentApiUrl, 'POST', '/llm/api-key', { api_key: apiKey })
  },

  testLlm(): Promise<LlmTestResult> {
    return request(config.agentApiUrl, 'POST', '/llm/test', {}, { timeoutMs: 60_000 })
  },

  /** RAG → Topic2 Evidence[]：按任务 scope 检索并把已审核文献数值编译为证据。 */
  evidenceCandidates(payload: {
    task_scope: {
      material: string | null
      laser_type: string | null
      geometry_type: string | null
      equipment_id: string | null
      target: string | null
    }
    query?: string | null
    top_k?: number
    include_unreviewed_candidates?: boolean
  }): Promise<{
    evidence: Record<string, unknown>[]
    retrieved_hits: number
    reviewed_hits: number
    evidence_status: string
  }> {
    return request(config.agentApiUrl, 'POST', '/e2p/evidence-candidates', payload, {
      timeoutMs: 120_000,
    })
  },

  createSession(title?: string): Promise<AgentSession> {
    return request(config.agentApiUrl, 'POST', '/chat/sessions', {
      title: title ?? '超快激光工艺智能工作台',
      mode: 'agent',
    })
  },

  chat(payload: AgentChatPayload): Promise<AgentChatResponse> {
    return request(config.agentApiUrl, 'POST', '/chat', payload, { timeoutMs: 120_000 })
  },

  listEquipmentProfiles(): Promise<EquipmentProfileBase[]> {
    return request(config.agentApiUrl, 'GET', '/equipment/profiles')
  },

  getEquipmentProfile(id: string): Promise<EquipmentProfile> {
    return request(config.agentApiUrl, 'GET', `/equipment/profiles/${id}`)
  },

  createEquipmentProfile(payload: EquipmentProfileCreate): Promise<EquipmentProfileCreated> {
    return request(config.agentApiUrl, 'POST', '/equipment/profiles', payload)
  },

  activateEquipmentProfile(id: string): Promise<{ equipment_profile_id: string; is_active: boolean }> {
    return request(config.agentApiUrl, 'POST', `/equipment/profiles/${id}/activate`)
  },

  machineBounds(): Promise<MachineBoundsResponse> {
    return request(config.agentApiUrl, 'GET', '/equipment/active/machine-bounds')
  },

  profileMachineBounds(profileId: string): Promise<MachineBoundsResponse> {
    return request(
      config.agentApiUrl,
      'GET',
      `/equipment/profiles/${encodeURIComponent(profileId)}/machine-bounds`,
    )
  },
}
