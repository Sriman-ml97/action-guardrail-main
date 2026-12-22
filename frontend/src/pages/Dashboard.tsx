import { useQuery } from '@tanstack/react-query'
import { getAuditLogs } from '@/api/audit'
import { getHealth } from '@/api/health'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { DecisionBadge } from '@/components/common/Badge'
import { Spinner } from '@/components/common/Spinner'
import { Button } from '@/components/common/Button'
import { Activity, ShieldCheck, Ban, Clock, FileText } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell, Legend } from 'recharts'

export function Dashboard() {
  const { data: auditLogs, isLoading: logsLoading, error, refetch } = useQuery({
    queryKey: ['audit'],
    queryFn: () => getAuditLogs(),
    refetchInterval: 5000,
  })

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 10000,
  })

  if (logsLoading && !auditLogs) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
        <div className="grid gap-4 grid-cols-2 lg:grid-cols-5">
          {[...Array(5)].map((_, i) => (
            <Card key={i}>
              <CardContent className="p-4 lg:p-6">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-muted">
                    <div className="h-4 w-4 bg-muted-foreground/20 rounded" />
                  </div>
                  <div className="space-y-2">
                    <div className="h-3 w-16 bg-muted-foreground/20 rounded animate-pulse" />
                    <div className="h-5 w-10 bg-muted-foreground/20 rounded animate-pulse" />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <Card><CardContent className="h-[314px] flex items-center justify-center"><Spinner /></CardContent></Card>
          <Card><CardContent className="h-[314px] flex items-center justify-center"><Spinner /></CardContent></Card>
        </div>
        <Card><CardContent className="h-[100px] flex items-center justify-center"><Spinner /></CardContent></Card>
      </div>
    )
  }

  if (error) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
        <Card>
          <CardContent className="flex flex-col items-center justify-center h-64 gap-4">
            <p className="text-muted-foreground">Failed to load dashboard data</p>
            <Button variant="outline" onClick={() => refetch()}>Retry</Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  const logs = auditLogs?.items ?? []

  const stats = {
    total: logs.length,
    allowed: logs.filter((l) => l.decision === 'allow').length,
    blocked: logs.filter((l) => l.decision === 'block').length,
    pending_hitl: logs.filter((l) => l.decision === 'require_hitl' && l.execution_status === 'pending').length,
    log_and_allow: logs.filter((l) => l.decision === 'log_and_allow').length,
  }

  const decisionData = [
    { name: 'Allowed', value: stats.allowed, color: '#10b981' },
    { name: 'Blocked', value: stats.blocked, color: '#ef4444' },
    { name: 'HITL', value: stats.pending_hitl, color: '#f59e0b' },
    { name: 'Log & Allow', value: stats.log_and_allow, color: '#3b82f6' },
  ].filter((d) => d.value > 0)

  const toolUsage = Object.entries(
    logs.reduce<Record<string, number>>((acc, l) => {
      acc[l.tool] = (acc[l.tool] || 0) + 1
      return acc
    }, {}),
  )
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 5)

  const recent = logs.slice(0, 5)

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>

      <div className="grid gap-4 grid-cols-2 lg:grid-cols-5">
        <StatCard icon={Activity} label="Total Actions" value={stats.total} />
        <StatCard icon={ShieldCheck} label="Allowed" value={stats.allowed} color="text-emerald-600" />
        <StatCard icon={Ban} label="Blocked" value={stats.blocked} color="text-red-600" />
        <StatCard icon={Clock} label="Pending HITL" value={stats.pending_hitl} color="text-amber-600" />
        <StatCard icon={FileText} label="Log & Allow" value={stats.log_and_allow} color="text-blue-600" />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Actions by Decision</CardTitle>
          </CardHeader>
          <CardContent>
            {decisionData.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <PieChart>
                  <Pie data={decisionData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={80} label>
                    {decisionData.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Legend />
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-muted-foreground text-center py-8">No data yet</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-medium">Tool Usage</CardTitle>
          </CardHeader>
          <CardContent>
            {toolUsage.length > 0 ? (
              <ResponsiveContainer width="100%" height={250}>
                <BarChart data={toolUsage}>
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="value" fill="var(--primary)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <p className="text-sm text-muted-foreground text-center py-8">No data yet</p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">Recent Activity</CardTitle>
        </CardHeader>
        <CardContent>
          {recent.length > 0 ? (
            <div className="space-y-3">
              {recent.map((entry) => (
                <div key={entry.id} className="flex items-center justify-between py-2 border-b last:border-0">
                  <div className="flex items-center gap-3 min-w-0">
                    <span className="text-xs text-muted-foreground shrink-0">
                      {new Date(entry.timestamp).toLocaleTimeString()}
                    </span>
                    <span className="text-sm font-medium truncate">{entry.tool}</span>
                  </div>
                  <DecisionBadge decision={entry.decision} />
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground text-center py-4">No recent activity</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium">System Status</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-2">
            <span className={`h-2.5 w-2.5 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-500' : 'bg-red-500'}`} />
            <span className="text-sm">
              Backend: {health?.status === 'healthy' ? 'Healthy' : 'Unhealthy'}
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

function StatCard({
  icon: Icon,
  label,
  value,
  color,
}: {
  icon: React.ComponentType<{ className?: string }>
  label: string
  value: number
  color?: string
}) {
  return (
    <Card>
      <CardContent className="p-4 lg:p-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10">
            <Icon className={`h-4 w-4 ${color || 'text-primary'}`} />
          </div>
          <div>
            <p className="text-xs text-muted-foreground">{label}</p>
            <p className={`text-xl font-bold ${color || ''}`}>{value}</p>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}
