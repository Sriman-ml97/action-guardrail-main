import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { execute } from '@/api/actions'
import axios from 'axios'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { Input } from '@/components/common/Input'
import { Button } from '@/components/common/Button'
import { DecisionBadge, Badge } from '@/components/common/Badge'
import { useToast } from '@/components/common/Toast'
import type { ExecuteResponse } from '@/types'
import { Play, CheckCircle, AlertCircle } from 'lucide-react'

const schema = z.object({
  tool: z.string().min(1, 'Tool is required'),
  parameters: z.string().min(1, 'Parameters (JSON) are required'),
})

type FormData = z.infer<typeof schema>

export function ActionSimulator() {
  const { toast } = useToast()
  const [execResult, setExecResult] = useState<ExecuteResponse | null>(null)
  const [execLoading, setExecLoading] = useState(false)

  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      tool: 'database.delete',
      parameters: JSON.stringify({ count: 200 }, null, 2),
    },
  })

  const parseParams = (raw: string): Record<string, unknown> | null => {
    try {
      return JSON.parse(raw)
    } catch {
      return null
    }
  }

  const onExecute = async (data: FormData) => {
    const params = parseParams(data.parameters)
    if (!params) { toast('Invalid JSON parameters', 'error'); return }
    setExecLoading(true)
    setExecResult(null)
    try {
      const res = await execute({ tool: data.tool, parameters: params })
      setExecResult(res)
      toast(`Execution: ${res.status}`, res.status === 'executed' ? 'success' : 'error')
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err) && err.response?.data?.detail
        ? err.response.data.detail
        : 'Execution failed'
      toast(msg, 'error')
    } finally {
      setExecLoading(false)
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-2xl font-bold tracking-tight">Action Simulator</h1>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">Test Action Execution</CardTitle>
        </CardHeader>
        <CardContent>
          <form className="space-y-4">
            <Input
              id="tool"
              label="Tool"
              placeholder="e.g. database.delete"
              error={errors.tool?.message}
              {...register('tool')}
            />
            <div className="flex flex-col gap-1.5">
              <label htmlFor="params" className="text-sm font-medium">Parameters (JSON)</label>
              <textarea
                id="params"
                rows={4}
                className="flex w-full rounded-lg border border-input bg-background px-3 py-2 text-sm font-mono ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                {...register('parameters')}
              />
              {errors.parameters && <p className="text-xs text-destructive">{errors.parameters.message}</p>}
            </div>

            <div className="flex gap-3">
              <Button type="button" onClick={handleSubmit(onExecute)} loading={execLoading}>
                <Play className="h-4 w-4" />
                Execute
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {execResult && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Execution Result</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="flex items-center gap-2">
              {execResult.status === 'executed' ? (
                <CheckCircle className="h-4 w-4 text-emerald-500" />
              ) : (
                <AlertCircle className="h-4 w-4 text-amber-500" />
              )}
              <span className="text-sm font-medium capitalize">{execResult.status}</span>
            </div>
            {execResult.decision && (
              <div className="flex items-center gap-2">
                <span className="text-sm text-muted-foreground">Decision:</span>
                <DecisionBadge decision={execResult.decision} />
              </div>
            )}
            {execResult.reason && <p className="text-sm text-muted-foreground">{execResult.reason}</p>}
            {execResult.result && (
              <div>
                <span className="text-sm text-muted-foreground">Result:</span>
                <pre className="mt-1 rounded-lg bg-muted p-3 text-xs font-mono overflow-x-auto">
                  {JSON.stringify(execResult.result, null, 2)}
                </pre>
              </div>
            )}
            {execResult.request_id && (
              <Badge variant="info">HITL Request ID: {execResult.request_id}</Badge>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  )
}
