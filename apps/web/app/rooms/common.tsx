'use client'
import { useCallback, useEffect, useState } from 'react'
import { api } from '../lib'

export type Res = { id: number; room_id: number; guest_name: string; phone: string; check_in: string; check_out: string; status: string; note: string; key?: string }
export type Room = { id: number; dong: string; floor: number; ho: string; type_id: number | null; status: string; cleaning: string; reservations: Res[]; lock: { online: boolean; battery: number | null; warnings: string[] } | null }
export type Data = { property_name: string; pms: boolean; role: string; today: string; rooms: Room[]; types: { id: number; name: string; capacity: number }[] }
export const dongName = (d: string) => /^\d+$/.test(d) ? `${d}동` : d
export const byNumber = (a: string, b: string) => a.localeCompare(b, 'ko', { numeric: true })
export const when = (v: string) => `${v.slice(5, 10).replace('-', '/')} ${v.slice(11)}`
export const addDays = (d: string, n: number) => new Date(Date.parse(d) + n * 86400000).toISOString().slice(0, 10)
export const statusName: Record<string, string> = { confirmed: '확정', checked_in: '투숙 중', checked_out: '퇴실', cancelled: '취소', no_show: '노쇼' }

export function useRooms() {
  const [data, setData] = useState<Data>()
  const [error, setError] = useState('')
  const load = useCallback(() => api('/my/rooms').then(setData).catch(e => setError(e.message)), [])
  useEffect(() => { load(); const t = setInterval(load, 10000); return () => clearInterval(t) }, [load])
  async function run(path: string, method = 'POST', body?: unknown) {
    setError('')
    try { await api(path, method, body); await load(); return true }
    catch (e) { setError((e as Error).message); return false }
  }
  return { data, error, setError, run }
}
type Run = ReturnType<typeof useRooms>['run']

export function ResForm({ data, roomId, res, run, onDone }: { data: Data; roomId: number; res?: Res; run: Run; onDone?: () => void }) {
  const staying = res?.status === 'checked_in'
  return <form style={{ display: 'grid', gap: 10 }} onSubmit={async e => {
    e.preventDefault()
    const form = e.currentTarget
    const f = Object.fromEntries(new FormData(form))
    const body = { ...f, room_id: Number(f.room_id ?? roomId), check_in: f.check_in ?? res?.check_in }
    if (await run(res ? `/my/reservations/${res.id}` : '/my/reservations', res ? 'PUT' : 'POST', body)) { form.reset(); onDone?.() }
  }}>
    <label>투숙객 이름<input name="guest_name" required defaultValue={res?.guest_name} /></label>
    <label>휴대폰 번호<input name="phone" type="tel" required defaultValue={res?.phone} /></label>
    {res && <label>객실 (이동)<select name="room_id" defaultValue={res.room_id}>{data.rooms.map(r => <option key={r.id} value={r.id}>{dongName(r.dong)} {r.ho}호</option>)}</select></label>}
    <label>체크인<input name="check_in" type="datetime-local" required disabled={staying} defaultValue={res?.check_in ?? `${data.today}T15:00`} /></label>
    <label>체크아웃 {staying && '(연장)'}<input name="check_out" type="datetime-local" required defaultValue={res?.check_out ?? `${addDays(data.today, 1)}T11:00`} /></label>
    <label>메모<input name="note" maxLength={200} defaultValue={res?.note} /></label>
    <button className="primary">{res ? '변경 저장' : '예약하기'}</button>
  </form>
}

export function ResCard({ data, res, run }: { data: Data; res: Res; run: Run }) {
  const future = res.check_in.slice(0, 10) > data.today
  const act = (a: string, q?: string) => (!q || confirm(q)) && run(`/my/reservations/${res.id}/${a}`)
  const open = res.status === 'confirmed' || res.status === 'checked_in'
  const [link, setLink] = useState('')
  async function resend() {
    try { setLink((await api(`/my/keys/${res.id}`, 'POST')).link ?? ''); run('/my/rooms', 'GET') }
    catch (e) { alert((e as Error).message) }
  }
  return <div className="box" style={{ flexShrink: 0 }}>
    <b>{res.guest_name}</b> · {res.phone} · {statusName[res.status]}<br />{when(res.check_in)} ~ {when(res.check_out)}
    {res.note && <><br /><small>{res.note}</small></>}
    {open && <>
      <div className="row" style={{ marginTop: 8 }}><span>🔑 모바일키 {res.key}</span>
        <button className="end" onClick={resend}>{res.key === '미발급' ? '발급' : '재발송'}</button>
        {res.key === '발급' && <button onClick={() => confirm('모바일키를 폐기할까요?') && run(`/my/keys/${res.id}`, 'DELETE')}>폐기</button>}</div>
      {link && <small>테스트 모드 링크: <a href={link} target="_blank" rel="noreferrer">고객 화면 열기</a></small>}
      <div className="row" style={{ margin: '8px 0' }}>
        {res.status === 'checked_in' ? <button className="primary" onClick={() => act('check-out', '체크아웃 처리할까요?')}>체크아웃</button> : <>
          <button className="primary" disabled={future} onClick={() => act('check-in')}>체크인</button>
          <button disabled={future} onClick={() => act('no-show', '노쇼 처리할까요?')}>노쇼</button>
          <button onClick={() => act('cancel', '예약을 취소할까요?')}>취소</button></>}
      </div>
      <details><summary>수정 · 연장 · 객실 이동</summary><div style={{ marginTop: 10 }}><ResForm key={res.room_id + res.check_out} data={data} roomId={res.room_id} res={res} run={run} /></div></details>
    </>}
  </div>
}
