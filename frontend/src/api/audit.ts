import client from './client'
import type { AuditEntry, PaginatedResponse } from '@/types'

export interface AuditLogParams {
  page?: number
  page_size?: number
  search?: string
  decision?: string
  tool?: string
}

export async function getAuditLogs(params?: AuditLogParams): Promise<PaginatedResponse<AuditEntry>> {
  const res = await client.get('/audit', { params })
  return res.data
}
