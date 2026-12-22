import type { HTMLAttributes, ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface CardProps extends HTMLAttributes<HTMLDivElement> {
  children: ReactNode
}

export function Card({ className, children, ...props }: CardProps) {
  return (
    <div className={cn('rounded-xl border bg-card text-card-foreground shadow-xs', className)} {...props}>
      {children}
    </div>
  )
}

export function CardHeader({ className, children, ...props }: CardProps) {
  return <div className={cn('flex flex-col gap-1.5 p-6 pb-3', className)} {...props}>{children}</div>
}

export function CardTitle({ className, children, ...props }: CardProps) {
  return <h3 className={cn('text-lg font-semibold leading-none tracking-tight', className)} {...props}>{children}</h3>
}

export function CardDescription({ className, children, ...props }: CardProps) {
  return <p className={cn('text-sm text-muted-foreground', className)} {...props}>{children}</p>
}

export function CardContent({ className, children, ...props }: CardProps) {
  return <div className={cn('p-6 pt-3', className)} {...props}>{children}</div>
}
