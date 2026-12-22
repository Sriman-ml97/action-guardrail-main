import client from './client'
import type { Policy, PolicyCreate, PolicyUpdate } from '@/types'

export async function getPolicies(): Promise<Policy[]> {
  const res = await client.get('/policies')
  return res.data.items
}

export async function getPolicy(id: number): Promise<Policy> {
  const res = await client.get(`/policies/${id}`)
  return res.data
}

export async function createPolicy(data: PolicyCreate): Promise<Policy> {
  const res = await client.post('/policies', data)
  return res.data
}

export async function updatePolicy(id: number, data: PolicyUpdate): Promise<Policy> {
  const res = await client.put(`/policies/${id}`, data)
  return res.data
}

export async function deletePolicy(id: number): Promise<void> {
  await client.delete(`/policies/${id}`)
}

export async function togglePolicy(id: number): Promise<{ rule_id: string; enabled: boolean }> {
  const res = await client.post(`/policies/${id}/toggle`)
  return res.data
}
