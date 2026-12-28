'use client'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import { useLoad } from '../lib'

export default function Layout({ children }: { children: React.ReactNode }) {
  const path = usePathname()
  const { data } = useLoad<{ pms: boolean; role: string }>('/my/rooms')
  const links = [['/rooms', '객실 현황'],
    ...(data?.pms && data.role !== 'housekeeping' ? [['/rooms/calendar', '예약판'], ['/rooms/guests', '고객']] : []),
    ...(data?.role === 'property_owner' ? [['/rooms/manage', '객실 유형·직원']] : [])]
  return <><nav className="tabs">{links.map(([h, l]) => <Link key={h} href={h} aria-current={path === h ? 'page' : undefined}>{l}</Link>)}</nav>{children}</>
}
