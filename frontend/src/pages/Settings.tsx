import { useQuery } from '@tanstack/react-query'
import { getHealth } from '@/api/health'
import { useAuth } from '@/contexts/AuthContext'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/common/Card'
import { Badge } from '@/components/common/Badge'
import { Shield, User, Server, Activity } from 'lucide-react'

export function Settings() {
  const { user } = useAuth()
  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: getHealth,
    refetchInterval: 10000,
  })

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold tracking-tight">Settings</h1>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <User className="h-4 w-4" />
            User Profile
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <Row label="Username" value={user?.username || '-'} />
          <Row label="Email" value={user?.email || '-'} />
          <Row label="Role" value={<Badge variant="info" className="capitalize">{user?.role || '-'}</Badge>} />
          <Row label="Active" value={user?.is_active ? <Badge variant="success">Yes</Badge> : <Badge variant="danger">No</Badge>} />
          <Row label="Created" value={user?.created_at ? new Date(user.created_at).toLocaleDateString() : '-'} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Server className="h-4 w-4" />
            Application
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <Row label="Application" value="AI Action Guardrails" />
          <Row label="Version" value="0.1.0" />
          <Row label="Backend Status" value={
            <span className="flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-500' : 'bg-red-500'}`} />
              {health?.status === 'healthy' ? 'Healthy' : 'Unhealthy'}
            </span>
          } />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-sm font-medium flex items-center gap-2">
            <Shield className="h-4 w-4" />
            Permissions
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            Your role determines what you can access in the dashboard.
          </p>
          {user && (
            <div className="mt-3 space-y-1.5">
              <PermissionItem label="Dashboard" allowed />
              <PermissionItem label="Audit Logs" allowed={['admin', 'reviewer', 'auditor'].includes(user.role)} />
              <PermissionItem label="HITL Queue" allowed={['admin', 'reviewer'].includes(user.role)} />
              <PermissionItem label="Policies" allowed={['admin', 'auditor'].includes(user.role)} />
              <PermissionItem label="Action Simulator" allowed={['admin', 'user'].includes(user.role)} />
              <PermissionItem label="Policy Dry Run" allowed={['admin', 'user'].includes(user.role)} />
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between py-1.5">
      <span className="text-sm text-muted-foreground">{label}</span>
      <span className="text-sm font-medium">{value}</span>
    </div>
  )
}

function PermissionItem({ label, allowed }: { label: string; allowed: boolean }) {
  return (
    <div className="flex items-center gap-2 text-sm">
      <Activity className={`h-3.5 w-3.5 ${allowed ? 'text-emerald-500' : 'text-muted-foreground'}`} />
      <span className={allowed ? '' : 'text-muted-foreground'}>{label}</span>
      <Badge variant={allowed ? 'success' : 'default'}>{allowed ? 'Access' : 'Restricted'}</Badge>
    </div>
  )
}
