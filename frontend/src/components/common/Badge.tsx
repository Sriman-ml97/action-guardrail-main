import { cn } from '@/lib/utils'
import type { ReactNode } from 'react'

interface BadgeProps {
  children: ReactNode
  variant?: 'default' | 'success' | 'warning' | 'danger' | 'info'
  className?: string
}

const colors: Record<string, string> = {
  default: 'bg-secondary text-secondary-foreground',
  success: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-100',
  warning: 'bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-100',
  danger: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-100',
  info: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-100',
}

export function Badge({ children, variant = 'default', className }: BadgeProps) {
  return (
    <span className={cn('inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium', colors[variant], className)}>
      {children}
    </span>
  )
}

export function DecisionBadge({ decision }: { decision: string }) {
  const map: Record<string, { label: string; variant: 'success' | 'danger' | 'warning' | 'info' }> = {
    allow: { label: 'Allow', variant: 'success' },
    block: { label: 'Block', variant: 'danger' },
    require_hitl: { label: 'Require HITL', variant: 'warning' },
    log_and_allow: { label: 'Log & Allow', variant: 'info' },
  }
  const { label, variant } = map[decision] || { label: decision, variant: 'default' as const }
  return <Badge variant={variant}>{label}</Badge>
}
