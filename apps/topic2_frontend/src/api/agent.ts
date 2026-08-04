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

export const agentApi = {
  health(): Promise<{ status: string; api_version: string }> {
    return request(config.agentApiUrl, 'GET', '/health')
  },

  llmConfig(): Promise<{
    provider: string | null
    model: string | null
    api_base: string | null
    api_key_env: string | null
    api_key_available: boolean
  }> {
    return request(config.agentApiUrl, 'GET', '/llm/config')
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
}
