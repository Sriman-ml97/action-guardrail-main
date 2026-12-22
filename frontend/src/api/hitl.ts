import client from './client'
import type { HITLRequest, ExecuteResponse } from '@/types'

export async function getHITLRequests(): Promise<HITLRequest[]> {
  const res = await client.get('/hitl')
  return res.data
}

export async function approveHITL(id: number): Promise<ExecuteResponse> {
  const res = await client.post(`/hitl/${id}/approve`)
  return res.data
}

export async function rejectHITL(id: number): Promise<ExecuteResponse> {
  const res = await client.post(`/hitl/${id}/reject`)
  return res.data
}
