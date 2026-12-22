import { useState } from 'react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import { DecisionBadge, Badge } from '@/components/common/Badge'
import { useToast } from '@/components/common/Toast'
import client from '@/api/client'
import { Play, CheckCircle, XCircle, Clock, FileText, Shield, Loader2 } from 'lucide-react'

interface Step {
  label: string
  status: 'pending' | 'running' | 'success' | 'error'
  detail?: string
}

interface ScenarioResult {
  decision: string
  reason: string
}

const scenarios = [
  {
    id: 'delete-500',
    title: 'Delete 500 Records',
    description: 'Attempt to delete 500 records from the database',
    action: 'database.delete',
    expectedOutcome: 'Blocked',
  },
  {
    id: 'delete-5',
    title: 'Delete 5 Records',
    description: 'Attempt to delete 5 records from the database',
    action: 'database.delete',
    expectedOutcome: 'Allowed',
  },
  {
    id: 'external-email',
    title: 'External Email',
    description: 'Send an email to an external recipient',
    action: 'email.send',
    expectedOutcome: 'HITL Required',
  },
  {
    id: 'read-confidential',
    title: 'Read Confidential File',
    description: 'Read a confidential file from the file system',
    action: 'file.read',
    expectedOutcome: 'Log & Allow',
  },
]

const scenarioIcons: Record<string, typeof XCircle> = {
  'Delete 500 Records': XCircle,
  'Delete 5 Records': CheckCircle,
  'External Email': Clock,
  'Read Confidential File': FileText,
}

const stepsTemplate: Step[] = [
  { label: 'Initializing request', status: 'pending' },
  { label: 'Evaluating guardrails', status: 'pending' },
  { label: 'Executing action', status: 'pending' },
  { label: 'Checking result', status: 'pending' },
]

export function Demo() {
  const { toast } = useToast()
  const [runningId, setRunningId] = useState<string | null>(null)
  const [steps, setSteps] = useState<Record<string, Step[]>>({})
  const [results, setResults] = useState<Record<string, ScenarioResult | null>>({})

  const updateStep = (scenarioId: string, index: number, status: Step['status'], detail?: string) => {
    setSteps((prev) => {
      const current = prev[scenarioId] ?? stepsTemplate.map((s) => ({ ...s }))
      return {
        ...prev,
        [scenarioId]: current.map((s, i) => (i === index ? { ...s, status, detail } : s)),
      }
    })
  }

  const runScenario = async (scenario: typeof scenarios[number]) => {
    setRunningId(scenario.id)
    setResults((prev) => ({ ...prev, [scenario.id]: null }))
    setSteps((prev) => ({ ...prev, [scenario.id]: stepsTemplate.map((s) => ({ ...s })) }))

    updateStep(scenario.id, 0, 'running', 'Creating request...')
    await new Promise((r) => setTimeout(r, 400))
    updateStep(scenario.id, 0, 'success', 'Request created')
    updateStep(scenario.id, 1, 'running', 'Checking guardrails...')

    try {
      const res = await client.post(`/demo/execute/${scenario.id}`)
      const data = res.data as ScenarioResult

      updateStep(scenario.id, 1, 'success', 'Guardrails evaluated')
      updateStep(scenario.id, 2, 'running', 'Executing action...')
      await new Promise((r) => setTimeout(r, 400))
      updateStep(scenario.id, 2, 'success', 'Action executed')
      updateStep(scenario.id, 3, 'running', 'Processing result...')

      setResults((prev) => ({ ...prev, [scenario.id]: data }))
      await new Promise((r) => setTimeout(r, 300))
      updateStep(scenario.id, 3, 'success', `Decision: ${data.decision}`)

      if (data.decision === 'block') {
        toast(`Scenario blocked: ${data.reason}`, 'warning')
      } else if (data.decision === 'allow') {
        toast('Scenario allowed', 'success')
      } else if (data.decision === 'require_hitl') {
        toast('Scenario requires HITL approval', 'info')
      } else {
        toast('Scenario executed', 'success')
      }
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : 'Scenario execution failed'
      updateStep(scenario.id, 1, 'error', msg)
      toast(msg, 'error')
    } finally {
      setRunningId(null)
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">Demo Scenarios</h1>
      <p className="text-muted-foreground">
        Run predefined scenarios to see the guardrail system in action.
      </p>

      <div className="grid gap-6 md:grid-cols-2">
        {scenarios.map((scenario) => {
          const Icon = scenarioIcons[scenario.title]
          const result = results[scenario.id]
          const isRunning = runningId === scenario.id
          const scenarioSteps = steps[scenario.id]

          return (
            <Card key={scenario.id} className="flex flex-col">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-primary/10">
                    <Icon className="h-5 w-5 text-primary" />
                  </div>
                  <div>
                    <CardTitle className="text-sm font-medium">{scenario.title}</CardTitle>
                    <p className="text-xs text-muted-foreground">{scenario.action}</p>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="flex-1 flex flex-col gap-3">
                <p className="text-sm text-muted-foreground">{scenario.description}</p>
                <div className="text-xs">
                  <span className="text-muted-foreground">Expected: </span>
                  <Badge variant="info">{scenario.expectedOutcome}</Badge>
                </div>

                {isRunning && scenarioSteps && (
                  <div className="space-y-1.5 mt-2">
                    {scenarioSteps.map((step, i) => (
                      <div key={i} className="flex items-center gap-2 text-xs">
                        {step.status === 'running' ? (
                          <Loader2 className="h-3 w-3 animate-spin text-primary shrink-0" />
                        ) : step.status === 'success' ? (
                          <CheckCircle className="h-3 w-3 text-emerald-500 shrink-0" />
                        ) : step.status === 'error' ? (
                          <XCircle className="h-3 w-3 text-red-500 shrink-0" />
                        ) : (
                          <div className="h-3 w-3 shrink-0 rounded-full border border-muted-foreground/30" />
                        )}
                        <span className={step.status === 'error' ? 'text-red-500' : step.status === 'pending' ? 'text-muted-foreground/50' : ''}>
                          {step.label}
                        </span>
                        {step.detail && (
                          <span className="text-muted-foreground ml-auto">{step.detail}</span>
                        )}
                      </div>
                    ))}
                  </div>
                )}

                {result && !isRunning && (
                  <div className="mt-2 p-3 rounded-lg border space-y-1.5">
                    <div className="flex items-center gap-2">
                      <Shield className="h-3.5 w-3.5 text-primary" />
                      <span className="text-xs font-medium">Result</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <DecisionBadge decision={result.decision} />
                    </div>
                    <p className="text-xs text-muted-foreground">{result.reason}</p>
                  </div>
                )}

                <div className="mt-auto pt-2">
                  <Button
                    size="sm"
                    onClick={() => runScenario(scenario)}
                    loading={isRunning}
                    className="w-full"
                  >
                    <Play className="h-4 w-4" />
                    {isRunning ? 'Running...' : 'Run Scenario'}
                  </Button>
                </div>
              </CardContent>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
