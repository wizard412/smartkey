'use client'
import { usePathname } from 'next/navigation'

export default function AppHeader() {
  const path = usePathname()
  if (path === '/' || path === '/enter' || path === '/k') return null
  return <header className="topbar"><strong>SmartKey</strong><span>{path.startsWith('/admin') ? 'Solution admin' : 'Property Owner'}</span></header>
}
