import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { getHITLRequests, approveHITL, rejectHITL } from '@/api/hitl'
import { Card, CardContent } from '@/components/common/Card'
import { Button } from '@/components/common/Button'
import { Badge } from '@/components/common/Badge'
import { PageSpinner } from '@/components/common/Spinner'
import { useToast } from '@/components/common/Toast'
import { ConfirmDialog } from '@/components/common/ConfirmDialog'
import { Clock, CheckCircle, XCircle } from 'lucide-react'

export function HITL() {
  const queryClient = useQueryClient()
  const { toast } = useToast()
  const [confirmAction, setConfirmAction] = useState<{ id: number; type: 'approve' | 'reject' } | null>(null)

  const { data: requests, isLoading, error, refetch } = useQuery({
    queryKey: ['hitl'],
    queryFn: getHITLRequests,
    refetchInterval: 3000,
  })

  const approveMutation = useMutation({
    mutationFn: approveHITL,
    onSuccess: () => {
      toast('HITL request approved', 'success')
      queryClient.invalidateQueries({ queryKey: ['hitl'] })
      queryClient.invalidateQueries({ queryKey: ['audit'] })
      setConfirmAction(null)
    },
    onError: () => {
      toast('Failed to approve request', 'error')
      setConfirmAction(null)
    },
  })

  const rejectMutation = useMutation({
    mutationFn: rejectHITL,
    onSuccess: () => {
      toast('HITL request rejected', 'success')
      queryClient.invalidateQueries({ queryKey: ['hitl'] })
      queryClient.invalidateQueries({ queryKey: ['audit'] })
      setConfirmAction(null)
    },
    onError: () => {
      toast('Failed to reject request', 'error')
      setConfirmAction(null)
    },
  })

  if (isLoading) return <PageSpinner />
  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-64 gap-4">
        <p className="text-muted-foreground">Failed to load HITL requests</p>
        <Button variant="outline" onClick={() => refetch()}>Retry</Button>
      </div>
    )
  }

  const pending = (requests || []).filter((r) => r.status === 'pending')

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold tracking-tight">HITL Queue</h1>
        <Badge variant="warning">{pending.length} pending</Badge>
      </div>

      {pending.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <CheckCircle className="h-10 w-10 text-emerald-500 mx-auto mb-3" />
            <p className="text-muted-foreground">No pending HITL requests</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {pending.map((req) => (
            <Card key={req.id}>
              <CardContent className="p-5">
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div className="space-y-2 min-w-0 flex-1">
                    <div className="flex items-center gap-2 flex-wrap">
                      <code className="rounded bg-muted px-2 py-0.5 text-sm font-medium">{req.tool}</code>
                      <Badge variant="warning">Pending</Badge>
                    </div>
                    <div className="flex items-center gap-2 text-sm text-muted-foreground">
                      <Clock className="h-3.5 w-3.5" />
                      <span>{new Date(req.requested_at).toLocaleString()}</span>
                    </div>
                    {req.reason && (
                      <p className="text-sm text-muted-foreground">{req.reason}</p>
                    )}
                    <div>
                      <code className="text-xs text-muted-foreground break-all">
                        {JSON.stringify(req.parameters, null, 1)}
                      </code>
                    </div>
                  </div>
                  <div className="flex gap-2 shrink-0">
                    <Button
                      variant="destructive"
                      size="sm"
                      onClick={() => setConfirmAction({ id: req.id, type: 'reject' })}
                      loading={rejectMutation.isPending && rejectMutation.variables === req.id}
                    >
                      <XCircle className="h-4 w-4" />
                      Reject
                    </Button>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => setConfirmAction({ id: req.id, type: 'approve' })}
                      loading={approveMutation.isPending && approveMutation.variables === req.id}
                    >
                      <CheckCircle className="h-4 w-4" />
                      Approve
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={confirmAction !== null}
        title={confirmAction?.type === 'approve' ? 'Approve Request' : 'Reject Request'}
        message={
          confirmAction?.type === 'approve'
            ? 'Are you sure you want to approve this HITL request? The action will be executed.'
            : 'Are you sure you want to reject this HITL request? The action will be blocked.'
        }
        variant={confirmAction?.type === 'approve' ? 'warning' : 'danger'}
        confirmLabel={confirmAction?.type === 'approve' ? 'Approve' : 'Reject'}
        loading={
          (confirmAction?.type === 'approve' && approveMutation.isPending) ||
          (confirmAction?.type === 'reject' && rejectMutation.isPending)
        }
        onConfirm={() => {
          if (confirmAction?.type === 'approve') approveMutation.mutate(confirmAction.id)
          else if (confirmAction?.type === 'reject') rejectMutation.mutate(confirmAction.id)
        }}
        onCancel={() => setConfirmAction(null)}
      />
    </div>
  )
}
