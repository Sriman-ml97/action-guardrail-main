import { NavLink } from 'react-router-dom'
import { cn } from '@/lib/utils'
import { useAuth } from '@/contexts/AuthContext'
import {
  LayoutDashboard,
  ScrollText,
  ClipboardList,
  ShieldCheck,
  PlayCircle,
  Settings,
  Shield,
  MessageSquare,
  FlaskConical,
  Eye,
} from 'lucide-react'

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, roles: ['admin', 'reviewer', 'auditor', 'user'] },
  { to: '/chat', label: 'Guardrail', icon: MessageSquare, roles: ['admin', 'reviewer', 'auditor', 'user'] },
  { to: '/audit', label: 'Audit Logs', icon: ScrollText, roles: ['admin', 'reviewer', 'auditor'] },
  { to: '/hitl', label: 'HITL Queue', icon: ClipboardList, roles: ['admin', 'reviewer'] },
  { to: '/policies', label: 'Policies', icon: ShieldCheck, roles: ['admin', 'auditor'] },
  { to: '/simulator', label: 'Action Simulator', icon: PlayCircle, roles: ['admin', 'user'] },
  { to: '/dry-run', label: 'Policy Dry Run', icon: Eye, roles: ['admin', 'user'] },
  { to: '/demo', label: 'Demo', icon: FlaskConical, roles: ['admin', 'reviewer', 'auditor', 'user'] },
  { to: '/settings', label: 'Settings', icon: Settings, roles: ['admin', 'reviewer', 'auditor', 'user'] },
]

export function Sidebar() {
  const { user } = useAuth()

  const visible = navItems.filter(
    (item) => user && item.roles.includes(user.role),
  )

  return (
    <aside className="hidden lg:flex flex-col w-64 border-r bg-card h-screen sticky top-0">
      <div className="flex items-center gap-2 px-6 h-16 border-b">
        <Shield className="h-6 w-6 text-primary" />
        <span className="font-semibold text-lg">Guardrail</span>
      </div>
      <nav className="flex-1 p-4 space-y-1">
        {visible.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                isActive
                  ? 'bg-primary/10 text-primary'
                  : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
              )
            }
          >
            <item.icon className="h-4 w-4" />
            {item.label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}
