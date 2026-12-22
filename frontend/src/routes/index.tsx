import { createBrowserRouter, Navigate } from 'react-router-dom'
import { Layout } from '@/components/layout/Layout'
import { Login } from '@/pages/Login'
import { Dashboard } from '@/pages/Dashboard'
import { AuditLogs } from '@/pages/AuditLogs'
import { HITL } from '@/pages/HITL'
import { Policies } from '@/pages/Policies'
import { ActionSimulator } from '@/pages/ActionSimulator'
import { DryRun } from '@/pages/DryRun'
import { Settings } from '@/pages/Settings'
import { Guardrail } from '@/pages/Guardrail'
import { Demo } from '@/pages/Demo'

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <Login />,
  },
  {
    path: '/',
    element: <Layout />,
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      { path: 'dashboard', element: <Dashboard /> },
      { path: 'chat', element: <Guardrail /> },
      { path: 'audit', element: <AuditLogs /> },
      { path: 'hitl', element: <HITL /> },
      { path: 'policies', element: <Policies /> },
      { path: 'simulator', element: <ActionSimulator /> },
      { path: 'dry-run', element: <DryRun /> },
      { path: 'settings', element: <Settings /> },
      { path: 'demo', element: <Demo /> },
    ],
  },
])
