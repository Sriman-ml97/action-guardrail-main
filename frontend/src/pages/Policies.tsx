import { useState, useMemo } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getPolicies, createPolicy, updatePolicy, deletePolicy, togglePolicy } from '@/api/policy'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { Badge, DecisionBadge } from '@/components/common/Badge'
import { PageSpinner } from '@/components/common/Spinner'
import { Button } from '@/components/common/Button'
import { Input } from '@/components/common/Input'
import { Select } from '@/components/common/Select'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { useAuth } from '@/contexts/AuthContext'
import { useToast } from '@/components/common/Toast'
import { Search, Shield, Plus, Pencil, Trash2, ToggleLeft, ToggleRight, X, Eye } from 'lucide-react'
import type { Policy, PolicyCreate, PolicyUpdate } from '@/types'

const TOOLS = ['database.read', 'database.delete', 'filesystem.read', 'filesystem.delete', 'email.send']
const ACTIONS = ['allow', 'block', 'require_hitl', 'log_and_allow']
const EMPTY_CONDITION = '{}'

function conditionStr(c: Record<string, unknown>): string {
  return Object.keys(c).length ? JSON.stringify(c) : EMPTY_CONDITION
}

export function Policies() {
  const { user } = useAuth()
  const { toast } = useToast()
  const queryClient = useQueryClient()
  const isAdmin = user?.role === 'admin'

  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<number | null>(null)

  const [showForm, setShowForm] = useState(false)
  const [editing, setEditing] = useState<Policy | null>(null)
  const [conditionStrState, setConditionStrState] = useState('{}')
  const [form, setForm] = useState<PolicyCreate>({
    rule_id: '',
    tool: 'database.delete',
    condition: {},
    action: 'block',
    description: '',
    enabled: true,
  })

  const [deleteId, setDeleteId] = useState<number | null>(null)

  const { data: policies, isLoading, error, refetch } = useQuery({
    queryKey: ['policies'],
    queryFn: getPolicies,
  })

  const createMut = useMutation({
    mutationFn: createPolicy,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['policies'] })
      toast('Policy created', 'success')
      setShowForm(false)
      resetForm()
    },
    onError: (e: any) => toast(e?.response?.data?.detail?.message || 'Failed to create policy', 'error'),
  })

  const updateMut = useMutation({
    mutationFn: ({ id, data }: { id: number; data: PolicyUpdate }) => updatePolicy(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['policies'] })
      toast('Policy updated', 'success')
      setEditing(null)
      setShowForm(false)
      resetForm()
    },
    onError: (e: any) => toast(e?.response?.data?.detail?.message || 'Failed to update policy', 'error'),
  })

  const deleteMut = useMutation({
    mutationFn: (id: number) => deletePolicy(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['policies'] })
      toast('Policy deleted', 'success')
      setDeleteId(null)
      if (selected === deleteId) setSelected(null)
    },
    onError: () => toast('Failed to delete policy', 'error'),
  })

  const toggleMut = useMutation({
    mutationFn: (id: number) => togglePolicy(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['policies'] })
    },
  })

  const filtered = useMemo(() => {
    if (!policies) return []
    if (!search) return policies
    const q = search.toLowerCase()
    return policies.filter(
      (p) =>
        p.rule_id.toLowerCase().includes(q) ||
        p.tool.toLowerCase().includes(q) ||
        p.action.toLowerCase().includes(q),
    )
  }, [policies, search])

  function resetForm() {
    setForm({ rule_id: '', tool: 'database.delete', condition: {}, action: 'block', description: '', enabled: true })
    setConditionStrState('{}')
  }

  function openCreate() {
    resetForm()
    setEditing(null)
    setConditionStrState('{}')
    setShowForm(true)
  }

  function openEdit(p: Policy) {
    setEditing(p)
    setForm({
      rule_id: p.rule_id,
      tool: p.tool,
      condition: { ...p.condition },
      action: p.action,
      description: p.description || '',
      enabled: p.enabled,
    })
    setConditionStrState(conditionStr(p.condition))
    setShowForm(true)
  }

  function handleSubmit() {
    let parsedCondition: Record<string, unknown>
    try {
      const parsed = JSON.parse(conditionStrState)
      if (typeof parsed !== 'object' || parsed === null) {
        toast('Condition must be a valid JSON object', 'error')
        return
      }
      parsedCondition = parsed
    } catch {
      toast('Invalid JSON format in Condition', 'error')
      return
    }

    const cleaned = {
      ...form,
      condition: parsedCondition,
    }
    if (editing) {
      updateMut.mutate({ id: editing.id, data: cleaned })
    } else {
      createMut.mutate(cleaned)
    }
  }

  if (isLoading) return <PageSpinner />
  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <p className="text-muted-foreground">Failed to load policies</p>
        <Button variant="outline" onClick={() => refetch()}>Retry</Button>
      </div>
    )
  }

  const detail = policies?.find((p) => p.id === selected) || null

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight">Policies</h1>
        {isAdmin && (
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" />
            New Policy
          </Button>
        )}
      </div>

      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
        <input
          className="flex h-10 w-full max-w-md rounded-lg border border-input bg-background pl-9 pr-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          placeholder="Search policies..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      {/* Create / Edit Form */}
      {showForm && (
        <Card>
          <CardHeader>
            <CardTitle>{editing ? 'Edit Policy' : 'Create Policy'}</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4">
              <Input
                label="Rule ID"
                value={form.rule_id}
                disabled={!!editing}
                onChange={(e) => setForm({ ...form, rule_id: e.target.value })}
              />
              <Select
                label="Tool"
                value={form.tool}
                options={TOOLS.map((t) => ({ value: t, label: t }))}
                onChange={(e) => setForm({ ...form, tool: e.target.value })}
              />
              <Select
                label="Action"
                value={form.action}
                options={ACTIONS.map((a) => ({ value: a, label: a.replace('_', ' ') }))}
                onChange={(e) => setForm({ ...form, action: e.target.value })}
              />
              <Input
                label="Condition (JSON)"
                value={conditionStrState}
                onChange={(e) => setConditionStrState(e.target.value)}
              />
              <div className="col-span-2">
                <Input
                  label="Description"
                  value={form.description || ''}
                  onChange={(e) => setForm({ ...form, description: e.target.value })}
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-4">
              <Button variant="outline" onClick={() => { setShowForm(false); resetForm(); setEditing(null) }}>
                Cancel
              </Button>
              <Button onClick={handleSubmit} loading={createMut.isPending || updateMut.isPending}>
                {editing ? 'Update' : 'Create'}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Policy List */}
      <div className="grid gap-4">
        {filtered.map((policy) => (
          <Card key={policy.id} className="hover:shadow-md transition-shadow">
            <CardContent className="p-5">
              <div className="flex items-start justify-between gap-4">
                <div className="space-y-1.5 min-w-0 flex-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <Shield className="h-4 w-4 text-primary shrink-0" />
                    <span className="font-medium">{policy.rule_id}</span>
                    <Badge variant={policy.enabled ? 'success' : 'default'}>
                      {policy.enabled ? 'enabled' : 'disabled'}
                    </Badge>
                    <Badge variant="default">{policy.tool}</Badge>
                    <DecisionBadge decision={policy.action} />
                  </div>
                  <div className="text-sm text-muted-foreground">
                    <span className="font-medium">Condition: </span>
                    {conditionStr(policy.condition)}
                    {policy.description && <span className="ml-2">— {policy.description}</span>}
                  </div>
                </div>
                <div className="flex items-center gap-1 shrink-0">
                  {isAdmin && (
                    <>
                      <Button variant="ghost" size="sm" onClick={() => toggleMut.mutate(policy.id)} title="Toggle enable/disable">
                        {policy.enabled ? <ToggleRight className="h-4 w-4" /> : <ToggleLeft className="h-4 w-4" />}
                      </Button>
                      <Button variant="ghost" size="sm" onClick={() => openEdit(policy)} title="Edit">
                        <Pencil className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="sm" onClick={() => setDeleteId(policy.id)} title="Delete">
                        <Trash2 className="h-4 w-4 text-destructive" />
                      </Button>
                    </>
                  )}
                  <Button variant="ghost" size="sm" onClick={() => setSelected(policy.id === selected ? null : policy.id)}>
                    {selected === policy.id ? <X className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </Button>
                </div>
              </div>
              {selected === policy.id && detail && (
                <div className="mt-4 pt-4 border-t space-y-2">
                  <h4 className="text-sm font-medium">Policy Details</h4>
                  <div className="grid grid-cols-2 gap-2 text-sm">
                    <div><span className="text-muted-foreground">ID:</span> {detail.id}</div>
                    <div><span className="text-muted-foreground">Rule ID:</span> {detail.rule_id}</div>
                    <div><span className="text-muted-foreground">Tool:</span> {detail.tool}</div>
                    <div><span className="text-muted-foreground">Action:</span> <DecisionBadge decision={detail.action} /></div>
                    <div><span className="text-muted-foreground">Condition:</span> <code>{conditionStr(detail.condition)}</code></div>
                    <div><span className="text-muted-foreground">Enabled:</span> {detail.enabled ? 'Yes' : 'No'}</div>
                    <div><span className="text-muted-foreground">Version:</span> {detail.version}</div>
                    <div><span className="text-muted-foreground">Created by:</span> {detail.created_by || '—'}</div>
                    <div><span className="text-muted-foreground">Created:</span> {detail.created_at}</div>
                    <div><span className="text-muted-foreground">Updated:</span> {detail.updated_at}</div>
                    {detail.description && (
                      <div className="col-span-2"><span className="text-muted-foreground">Description:</span> {detail.description}</div>
                    )}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
        {filtered.length === 0 && (
          <Card>
            <CardContent className="py-12 text-center text-muted-foreground">No policies found</CardContent>
          </Card>
        )}
      </div>

      <ConfirmDialog
        open={deleteId !== null}
        title="Delete Policy"
        message="Are you sure you want to delete this policy? This action cannot be undone."
        confirmLabel="Delete"
        onConfirm={() => deleteId !== null && deleteMut.mutate(deleteId)}
        onCancel={() => setDeleteId(null)}
        loading={deleteMut.isPending}
      />
    </div>
  )
}
