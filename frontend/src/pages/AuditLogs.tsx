import { useState, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getAuditLogs } from '@/api/audit'
import { Card, CardContent } from '@/components/common/Card'
import { Select } from '@/components/common/Select'
import { DecisionBadge, Badge } from '@/components/common/Badge'
import { PageSpinner } from '@/components/common/Spinner'
import { Search, ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/common/Button'

const PAGE_SIZE = 10

export function AuditLogs() {
  const [search, setSearch] = useState('')
  const [filterDecision, setFilterDecision] = useState('all')
  const [filterTool, setFilterTool] = useState('all')
  const [page, setPage] = useState(1)

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['audit', page, filterDecision, filterTool, search],
    queryFn: () => getAuditLogs({ page, page_size: PAGE_SIZE, search: search || undefined, decision: filterDecision !== 'all' ? filterDecision : undefined, tool: filterTool !== 'all' ? filterTool : undefined }),
    refetchInterval: 5000,
  })

  const logs = data?.items ?? []
  const totalPages = data?.total_pages ?? 0

  const tools = useMemo(() => {
    if (!data?.items) return []
    return [...new Set(data.items.map((l) => l.tool))]
  }, [data])

  if (isLoading) return <PageSpinner />
  if (error) return <ErrorState onRetry={refetch} />

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold tracking-tight">Audit Logs</h1>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <input
            className="flex h-10 w-full rounded-lg border border-input bg-background pl-9 pr-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            placeholder="Search..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          />
        </div>
        <Select
          options={[
            { value: 'all', label: 'All Decisions' },
            { value: 'allow', label: 'Allow' },
            { value: 'block', label: 'Block' },
            { value: 'require_hitl', label: 'Require HITL' },
            { value: 'log_and_allow', label: 'Log & Allow' },
          ]}
          value={filterDecision}
          onChange={(e) => { setFilterDecision(e.target.value); setPage(1) }}
        />
        <Select
          options={[
            { value: 'all', label: 'All Tools' },
            ...tools.map((t) => ({ value: t, label: t })),
          ]}
          value={filterTool}
          onChange={(e) => { setFilterTool(e.target.value); setPage(1) }}
        />
      </div>

      <Card>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b bg-muted/50">
                  <Th>Timestamp</Th>
                  <Th>Tool</Th>
                  <Th>Parameters</Th>
                  <Th>Decision</Th>
                  <Th>Matched Rule</Th>
                  <Th>Execution</Th>
                  <Th>HITL</Th>
                  <Th>Reason</Th>
                </tr>
              </thead>
              <tbody>
                {logs.map((entry) => (
                  <tr key={entry.id} className="border-b hover:bg-muted/30">
                    <Td>{new Date(entry.timestamp).toLocaleString()}</Td>
                    <Td><code className="rounded bg-muted px-1.5 py-0.5 text-xs">{entry.tool}</code></Td>
                    <Td>
                      <code className="rounded bg-muted px-1.5 py-0.5 text-xs max-w-[150px] block truncate">
                        {JSON.stringify(entry.parameters)}
                      </code>
                    </Td>
                    <Td><DecisionBadge decision={entry.decision} /></Td>
                    <Td>{entry.matched_rule || '-'}</Td>
                    <Td><Badge variant={entry.execution_status === 'executed' ? 'success' : entry.execution_status === 'blocked' ? 'danger' : 'default'}>{entry.execution_status || '-'}</Badge></Td>
                    <Td>{entry.hitl_status || '-'}</Td>
                    <Td className="max-w-[200px] truncate text-muted-foreground">{entry.reason || '-'}</Td>
                  </tr>
                ))}
                {logs.length === 0 && (
                  <tr>
                    <td colSpan={8} className="text-center py-8 text-muted-foreground text-sm">No audit logs found</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {data && totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <Button variant="outline" size="sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      )}
    </div>
  )
}

function Th({ children }: { children: React.ReactNode }) {
  return <th className="px-4 py-3 text-left font-medium text-muted-foreground text-xs uppercase tracking-wider">{children}</th>
}

function Td({ children, className }: { children: React.ReactNode; className?: string }) {
  return <td className={`px-4 py-3 ${className || ''}`}>{children}</td>
}

function ErrorState({ onRetry }: { onRetry: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center h-64 gap-4">
      <p className="text-muted-foreground">Failed to load audit logs</p>
      <Button variant="outline" onClick={onRetry}>Retry</Button>
    </div>
  )
}
