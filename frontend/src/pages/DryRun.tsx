import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { evaluate } from '@/api/actions'
import axios from 'axios'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { Input } from '@/components/common/Input'
import { Button } from '@/components/common/Button'
import { DecisionBadge } from '@/components/common/Badge'
import { useToast } from '@/components/common/Toast'
import type { EvaluateResponse } from '@/types'
import { Play } from 'lucide-react'

const schema = z.object({
  tool: z.string().min(1, 'Tool is required'),
  parameters: z.string().min(1, 'Parameters (JSON) are required'),
})

type FormData = z.infer<typeof schema>

export function DryRun() {
  const { toast } = useToast()
  const [evalResult, setEvalResult] = useState<EvaluateResponse | null>(null)
  const [evalLoading, setEvalLoading] = useState(false)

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

  const onEvaluate = async (data: FormData) => {
    const params = parseParams(data.parameters)
    if (!params) {
      toast('Invalid JSON parameters', 'error')
      return
    }
    setEvalLoading(true)
    setEvalResult(null)
    try {
      const res = await evaluate({ tool: data.tool, parameters: params })
      setEvalResult(res)
      toast(`Evaluation: ${res.decision}`, res.decision === 'block' ? 'error' : 'success')
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err) && err.response?.data?.detail
        ? err.response.data.detail
        : 'Evaluation failed'
      toast(msg, 'error')
    } finally {
      setEvalLoading(false)
    }
  }

  return (
    <div className="space-y-6 max-w-3xl">
      <h1 className="text-2xl font-bold tracking-tight">Policy Dry Run</h1>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">Evaluate Action Policies (No Execution)</CardTitle>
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
              <Button type="button" onClick={handleSubmit(onEvaluate)} loading={evalLoading}>
                <Play className="h-4 w-4" />
                Run Dry Run
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {evalResult && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Evaluation Result</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">Decision:</span>
              <DecisionBadge decision={evalResult.decision} />
            </div>
            <div className="text-sm">
              <span className="text-muted-foreground">Matched Rule:</span>{' '}
              {evalResult.matched_rule || <span className="italic">None</span>}
            </div>
            <div className="text-sm">
              <span className="text-muted-foreground">Reason:</span> {evalResult.reason}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}
