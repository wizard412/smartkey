'use client'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'

export type Owner = { id: number; slug: string; property_name: string; owner_name: string; phone: string; email: string; pms: boolean; rooms: number; locks: number; initial_password?: string }
export type Room = { dong: string; floor: number; ho: string }

const BASE = process.env.NEXT_PUBLIC_BASE_DOMAIN || 'localhost'
export const tenant = () => location.hostname.endsWith('.' + BASE) ? location.hostname.slice(0, -BASE.length - 1) : ''

export async function api(path: string, method = 'GET', body?: unknown) {
  const r = await fetch('/api' + path, { method, headers: { 'content-type': 'application/json', 'x-tenant': tenant() }, body: body ? JSON.stringify(body) : undefined })
  const data = await r.json().catch(() => ({}))
  if (!r.ok) {
    if (r.status === 401 && path !== '/login') location.href = '/'
    throw new Error(typeof data.detail === 'string' ? data.detail : '입력값을 확인하세요')
  }
  return data
}
export function useLoad<T>(path: string) {
  const [data, setData] = useState<T>()
  const [error, setError] = useState('')
  useEffect(() => { api(path).then(setData).catch(e => setError(e.message)) }, [path])
  return { data, error }
}
export function SubHeader({ id, suffix }: { id: string; suffix: string }) {
  const router = useRouter()
  const { data } = useLoad<Owner[]>('/owners')
  return <div className="row">
    <button onClick={() => router.push('/admin')}>← Property 현황</button>
    <label className="check end">Property
      <select value={id} onChange={e => router.push(`/admin/${e.target.value}${suffix}`)}>
        {data?.map(o => <option key={o.id} value={o.id}>{o.property_name}</option>)}
      </select></label>
  </div>
}
