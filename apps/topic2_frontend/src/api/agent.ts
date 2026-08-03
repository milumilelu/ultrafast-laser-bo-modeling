/** Ultrafast Laser Agent adapter. The agent is an enhancement layer; its absence must not block Topic2 flows. */

import { config } from '../config'
import { request } from './client'
import type { AgentChatResponse, AgentSession } from './types'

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

  createSession(title?: string): Promise<AgentSession> {
    return request(config.agentApiUrl, 'POST', '/chat/sessions', {
      title: title ?? '超快激光工艺智能工作台',
      mode: 'agent',
    })
  },

  chat(payload: AgentChatPayload): Promise<AgentChatResponse> {
    return request(config.agentApiUrl, 'POST', '/chat', payload, { timeoutMs: 120_000 })
  },
}
