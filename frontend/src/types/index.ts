export interface User {
  id: number
  username: string
  email: string
  role: 'admin' | 'reviewer' | 'auditor' | 'user'
  is_active: boolean
  created_at: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
}

export interface RegisterRequest {
  username: string
  email: string
  password: string
  role: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface EvaluateRequest {
  tool: string
  parameters: Record<string, unknown>
}

export interface EvaluateResponse {
  decision: string
  matched_rule: string | null
  reason: string
}

export interface ExecuteRequest {
  tool: string
  parameters: Record<string, unknown>
}

export interface ExecuteResponse {
  status: string
  decision: string | null
  result: Record<string, unknown> | null
  reason: string | null
  request_id: number | null
}

export interface Policy {
  id: number
  rule_id: string
  tool: string
  condition: Record<string, unknown>
  action: string
  enabled: boolean
  version: number
  description: string | null
  tags: string[] | null
  category: string | null
  created_by: string | null
  created_at: string
  updated_at: string
}

export interface PolicyCreate {
  rule_id: string
  tool: string
  condition: Record<string, unknown>
  action: string
  description?: string
  tags?: string[]
  category?: string
  enabled?: boolean
}

export interface PolicyUpdate {
  tool?: string
  condition?: Record<string, unknown>
  action?: string
  description?: string
  tags?: string[]
  category?: string
  enabled?: boolean
}

export interface AuditEntry {
  id: number
  timestamp: string
  tool: string
  parameters: Record<string, unknown>
  decision: string
  matched_rule: string | null
  hitl_status: string | null
  execution_status: string | null
  reason: string | null
}

export interface HITLRequest {
  id: number
  tool: string
  parameters: Record<string, unknown>
  reason: string | null
  status: string
  requested_at: string
  reviewed_at: string | null
  reviewer: string | null
  decision: string | null
}

export interface HealthResponse {
  status: string
}

export type Decision = 'allow' | 'block' | 'require_hitl' | 'log_and_allow'

export interface AgentChatRequest {
  provider: string
  message: string
}

export interface ToolCallInfo {
  tool: string
  parameters: Record<string, unknown>
}

export interface AgentChatResponse {
  response: string | null
  tool_call: ToolCallInfo | null
  guardrail_decision: string | null
  matched_rule: string | null
  execution_status: string | null
  reason: string | null
  result: Record<string, unknown> | null
  request_id: number | null
  latency_seconds: number | null
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  tool_call?: ToolCallInfo | null
  guardrail_result?: {
    decision: string | null
    matched_rule: string | null
    execution_status: string | null
    reason: string | null
    latency: number | null
  }
}
