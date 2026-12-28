'use client'
import { useCallback, useEffect, useState } from 'react'
import { api } from '../lib'

type Key = { property_name: string; dong: string; floor: number; ho: string; check_in: string; check_out: string; usable: boolean; online: boolean }
const when = (v: string) => `${Number(v.slice(5, 7))}월 ${Number(v.slice(8, 10))}일 ${v.slice(11)}`

export default function GuestKey() {
  const [last4, setLast4] = useState('')
  const [key, setKey] = useState<Key>()
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const body = useCallback(() => ({ token: location.hash.slice(1), last4 }), [last4])
  const load = useCallback(() => api('/guest/key', 'POST', body()).then(setKey), [body])
  const verified = !!key
  useEffect(() => {
    if (!verified) return
    const t = setInterval(() => load().catch(e => { setKey(undefined); setMessage(e.message) }), 10000)
    return () => clearInterval(t)
  }, [verified, load])

  async function unlock() {
    if (!confirm('객실 문 앞에 계신가요? 확인을 누르면 문이 열립니다.')) return
    setBusy(true); setMessage('여는 중…')
    try { await api('/guest/unlock', 'POST', body()); setMessage('문이 열렸습니다') }
    catch (e) { setMessage((e as Error).message) }
    setBusy(false)
  }
  if (!key) return <main className="login"><h1>모바일키</h1>
    <form onSubmit={e => { e.preventDefault(); setMessage(''); load().catch(x => setMessage(x.message)) }} style={{ display: 'grid', gap: 12 }}>
      <label>휴대폰 번호 뒤 4자리<input value={last4} onChange={e => setLast4(e.target.value)} inputMode="numeric" pattern="[0-9]{4}" maxLength={4} required /></label>
      <button className="primary">확인</button>
      {message && <p role="alert" className="error">{message}</p>}
    </form></main>
  return <main className="guest">
    <div><p>{key.property_name}</p><h1>{key.ho}호</h1><p>{/^\d+$/.test(key.dong) ? key.dong + '동' : key.dong} {key.floor}층</p></div>
    <button className="unlock" onClick={unlock} disabled={busy || !key.usable || !key.online}>문열기</button>
    <p role="status">{message || (!key.usable ? '체크인 시각부터 사용할 수 있습니다' : key.online ? '● 도어록 연결됨' : '▲ 도어록 연결 안 됨 · 숙소에 연락하세요')}</p>
    <div className="period"><span>체크인<b>{when(key.check_in)}</b></span><span>체크아웃<b>{when(key.check_out)}</b></span></div>
  </main>
}
