import { useAuth } from '@/contexts/AuthContext'
import { useTheme } from '@/hooks/useTheme'
import { Button } from '@/components/common/Button'
import { useNavigate } from 'react-router-dom'
import { Sun, Moon, LogOut, User, Menu } from 'lucide-react'

interface TopNavProps {
  onMenuClick: () => void
}

export function TopNav({ onMenuClick }: TopNavProps) {
  const { user, logout } = useAuth()
  const { dark, toggle } = useTheme()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <header className="flex items-center justify-between h-16 px-4 lg:px-6 border-b bg-card">
      <div className="flex items-center gap-3">
        <button onClick={onMenuClick} className="lg:hidden cursor-pointer text-muted-foreground hover:text-foreground">
          <Menu className="h-5 w-5" />
        </button>
        <span className="text-sm text-muted-foreground hidden sm:block">
          {user?.role && <span className="capitalize">{user.role}</span>}
        </span>
      </div>
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="sm" onClick={toggle}>
          {dark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>
        <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-secondary text-sm">
          <User className="h-4 w-4 text-muted-foreground" />
          <span className="font-medium">{user?.username}</span>
        </div>
        <Button variant="ghost" size="sm" onClick={handleLogout}>
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  )
}
