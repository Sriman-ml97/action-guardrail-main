import client from './client'
import type { AgentChatRequest, AgentChatResponse } from '@/types'

export async function agentChat(data: AgentChatRequest): Promise<AgentChatResponse> {
  const res = await client.post('/agent/chat', data)
  return res.data
}

export async function getProviders(): Promise<string[]> {
  const res = await client.get('/agent/providers')
  return res.data.providers
}

export async function getAgentTools(): Promise<{ name: string; description: string; parameters: Record<string, unknown> }[]> {
  const res = await client.get('/agent/tools')
  return res.data
}
