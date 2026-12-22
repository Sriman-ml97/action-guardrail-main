import client from './client'
import type { EvaluateRequest, EvaluateResponse, ExecuteRequest, ExecuteResponse } from '@/types'

export async function evaluate(data: EvaluateRequest): Promise<EvaluateResponse> {
  const res = await client.post('/evaluate', data)
  return res.data
}

export async function execute(data: ExecuteRequest): Promise<ExecuteResponse> {
  const res = await client.post('/execute', data)
  return res.data
}
