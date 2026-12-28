'use client'
import { useEffect, useState } from 'react'
import { api } from '../../lib'
import { Res, statusName, when } from '../common'

type Guest = { name: string; phone: string; stays: number; history: (Res & { ho: string })[] }
export default function Guests() {
  const [q, setQ] = useState('')
  const [list, setList] = useState<Guest[]>([])
  const [error, setError] = useState('')
  useEffect(() => { api(`/my/guests?q=${encodeURIComponent(q)}`).then(setList).catch(e => setError(e.message)) }, [q])
  return <main><h1>고객 이력</h1>
    <label style={{ maxWidth: 320 }}>이름 또는 전화번호<input value={q} onChange={e => setQ(e.target.value)} /></label>
    {error && <p className="error">{error}</p>}
    {list.map(g => <details className="box" key={g.phone}><summary><b>{g.name}</b> · {g.phone} · 투숙 {g.stays}회</summary>
      {g.history.map(h => <p key={h.id}>{h.ho}호 · {when(h.check_in)} ~ {when(h.check_out)} · {statusName[h.status]} {h.note}</p>)}
    </details>)}
    {list.length === 0 && !error && <p>고객이 없습니다.</p>}
  </main>
}
