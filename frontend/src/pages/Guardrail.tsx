import { useState, useRef, useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { agentChat, getProviders } from '@/api/agent'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import { Select } from '@/components/common/Select'
import { DecisionBadge, Badge } from '@/components/common/Badge'
import { Spinner } from '@/components/common/Spinner'
import { useToast } from '@/components/common/Toast'
import type { ChatMessage } from '@/types'
import axios from 'axios'
import { Send, Bot, User, Shield, Zap, Clock, AlertCircle, CheckCircle } from 'lucide-react'

const generateId = () => {
  if (typeof window !== 'undefined' && window.crypto && window.crypto.randomUUID) {
    return window.crypto.randomUUID()
  }
  return Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15)
}

export function Guardrail() {
  const { toast } = useToast()
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const [input, setInput] = useState('')
  const [provider, setProvider] = useState('openai')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  const { data: providers } = useQuery({
    queryKey: ['providers'],
    queryFn: getProviders,
  })

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async () => {
    if (!input.trim() || loading) return
    const userMsg: ChatMessage = {
      id: generateId(),
      role: 'user',
      content: input,
    }
    setMessages((prev) => [...prev, userMsg])
    setInput('')
    setLoading(true)

    try {
      const res = await agentChat({ provider, message: userMsg.content })
      const assistantMsg: ChatMessage = {
        id: generateId(),
        role: 'assistant',
        content: res.response || '',
        tool_call: res.tool_call,
        guardrail_result: {
          decision: res.guardrail_decision,
          matched_rule: res.matched_rule,
          execution_status: res.execution_status,
          reason: res.reason,
          latency: res.latency_seconds,
        },
      }
      setMessages((prev) => [...prev, assistantMsg])
      if (res.execution_status === 'blocked') {
        toast(`Blocked: ${res.reason}`, 'warning')
      } else if (res.execution_status === 'executed') {
        toast('Action executed successfully', 'success')
      } else if (res.execution_status === 'pending_approval') {
        toast('Action requires HITL approval', 'info')
      }
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err) && err.response?.data?.detail
        ? err.response.data.detail
        : 'Chat failed'
      toast(msg, 'error')
      setMessages((prev) => [...prev, {
        id: generateId(),
        role: 'assistant',
        content: `Error: ${msg}`,
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="space-y-6 h-full flex flex-col">
      <h1 className="text-2xl font-bold tracking-tight">Guardrail</h1>

      <div className="flex gap-3 items-end">
        <Select
          id="provider"
          label="Provider"
          value={provider}
          onChange={(e) => setProvider(e.target.value)}
          options={(providers || []).map((p) => ({ value: p, label: p.charAt(0).toUpperCase() + p.slice(1) }))}
        />
      </div>

      <Card className="flex-1 flex flex-col min-h-0">
        <CardHeader>
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Bot className="h-4 w-4" />
            Conversation
          </CardTitle>
        </CardHeader>
        <CardContent className="flex-1 flex flex-col min-h-0 p-0">
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.length === 0 && (
              <div className="text-center py-12 text-muted-foreground">
                <Bot className="h-10 w-10 mx-auto mb-3 opacity-50" />
                <p>Send a message to execute a tool.</p>
                <p className="text-sm mt-1">Try "Delete 500 records" or "Send an email"</p>
              </div>
            )}
            {messages.map((msg) => (
              <div key={msg.id} className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : ''}`}>
                <div className={`max-w-[80%] ${msg.role === 'user' ? 'order-1' : ''}`}>
                  <div className={`flex items-start gap-2 ${msg.role === 'user' ? 'flex-row-reverse' : ''}`}>
                    <div className={`p-2 rounded-full shrink-0 ${msg.role === 'user' ? 'bg-primary/10' : 'bg-muted'}`}>
                      {msg.role === 'user' ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                    </div>
                    <div>
                      <div className={`rounded-xl px-4 py-2.5 text-sm ${
                        msg.role === 'user'
                          ? 'bg-primary text-primary-foreground'
                          : 'bg-muted'
                      }`}>
                        {msg.content || (msg.tool_call ? 'Generating tool call...' : '')}
                      </div>

                      {msg.tool_call && (
                        <div className="mt-2 space-y-1">
                          <div className="flex items-center gap-2 text-xs text-muted-foreground">
                            <Zap className="h-3 w-3" />
                            <span>Tool call:</span>
                            <code className="rounded bg-muted px-1.5 py-0.5 font-mono">{msg.tool_call.tool}</code>
                          </div>
                          <pre className="text-xs bg-muted/50 rounded-lg p-2 overflow-x-auto">
                            {JSON.stringify(msg.tool_call.parameters, null, 2)}
                          </pre>
                        </div>
                      )}

                      {msg.guardrail_result && msg.guardrail_result.decision && (
                        <div className="mt-2 rounded-lg border p-3 space-y-1.5">
                          <div className="flex items-center gap-2 text-xs font-medium">
                            <Shield className="h-3.5 w-3.5" />
                            Guardrail Decision
                          </div>
                          <div className="flex items-center gap-2">
                            <DecisionBadge decision={msg.guardrail_result.decision} />
                            {msg.guardrail_result.matched_rule && (
                              <Badge variant="default">{msg.guardrail_result.matched_rule}</Badge>
                            )}
                          </div>
                          {msg.guardrail_result.reason && (
                            <p className="text-xs text-muted-foreground">{msg.guardrail_result.reason}</p>
                          )}
                          <div className="flex items-center gap-3 text-xs text-muted-foreground">
                            <span className="flex items-center gap-1">
                              <Clock className="h-3 w-3" />
                              {msg.guardrail_result.latency?.toFixed(2)}s
                            </span>
                            <span className="flex items-center gap-1">
                              {msg.guardrail_result.execution_status === 'executed' ? (
                                <><CheckCircle className="h-3 w-3 text-emerald-500" /> Executed</>
                              ) : msg.guardrail_result.execution_status === 'blocked' || msg.guardrail_result.execution_status === 'not_executed' ? (
                                <><AlertCircle className="h-3 w-3 text-red-500" /> Not Executed</>
                              ) : (
                                <><Clock className="h-3 w-3 text-amber-500" /> {msg.guardrail_result.execution_status}</>
                              )}
                            </span>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex items-center gap-2 text-sm text-muted-foreground">
                <Spinner />
                Thinking...
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <div className="border-t p-4">
            <div className="flex gap-2">
              <input
                className="flex-1 h-10 rounded-lg border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                placeholder="Type a message..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={loading}
              />
              <Button onClick={handleSend} loading={loading} disabled={!input.trim()}>
                <Send className="h-4 w-4" />
                Send
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
