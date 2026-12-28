'use client'
import { useParams, useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { api, Room, SubHeader } from '../../../lib'

const groups = [['dong', '동', 999], ['floor', '층', 99], ['ho', '호', 99]] as const
type Key = 'dong' | 'floor' | 'ho'
const dongName = (d: string) => /^\d+$/.test(d) ? `${d}동` : d
const byNumber = (a: string, b: string) => a.localeCompare(b, 'ko', { numeric: true })

export default function Rooms() {
  const { id } = useParams<{ id: string }>()
  const router = useRouter()
  const [rooms, setRooms] = useState<Room[]>([])
  const [loaded, setLoaded] = useState(false)
  const [message, setMessage] = useState('')
  const [form, setForm] = useState({ dong: ['101', '101'], floor: ['1', '5'], ho: ['1', '4'] })
  useEffect(() => { setLoaded(false); api(`/owners/${id}/rooms`).then(r => { setRooms(r); setLoaded(true) }).catch(e => setMessage(e.message)) }, [id])

  const valid = groups.every(([k, , max]) => {
    const [a, b] = form[k].map(Number)
    return Number.isInteger(a) && Number.isInteger(b) && a >= 1 && b >= a && b <= max
  })
  const size = (k: Key) => Number(form[k][1]) - Number(form[k][0]) + 1
  const count = valid ? size('dong') * size('floor') * size('ho') : 0

  function set(k: Key, i: number, v: string) {
    const pair = [...form[k]]; pair[i] = v
    setForm({ ...form, [k]: pair })
  }
  function add() {
    if (count > 2000) { setMessage('한 번에 2,000실까지 추가할 수 있습니다'); return }
    const seen = new Set(rooms.map(r => `${r.dong}/${r.floor}/${r.ho}`))
    const next = [...rooms]
    for (let d = Number(form.dong[0]); d <= Number(form.dong[1]); d++)
      for (let f = Number(form.floor[0]); f <= Number(form.floor[1]); f++)
        for (let n = Number(form.ho[0]); n <= Number(form.ho[1]); n++) {
          const room = { dong: String(d), floor: f, ho: String(f * 100 + n) }
          if (!seen.has(`${room.dong}/${f}/${room.ho}`)) next.push(room)
        }
    setMessage(`${next.length - rooms.length}실을 추가했습니다. 저장해야 반영됩니다.`)
    setRooms(next)
  }
  async function save() {
    try { await api(`/owners/${id}/rooms`, 'PUT', rooms); router.push('/admin') }
    catch (e) { setMessage((e as Error).message) }
  }
  const dongs = [...new Set(rooms.map(r => r.dong))].sort(byNumber)
  return <main><SubHeader id={id} suffix="/rooms" /><h1>객실 구성 (동 · 층 · 호)</h1>
    <section className="box">
      <h2 style={{ marginTop: 0 }}>일괄 추가</h2>
      <div className="ranges">
        {groups.map(([k, label, max]) => <fieldset key={k}>
          <legend>{label}</legend>
          {['시작', '끝'].map((t, i) => <label key={t}>{t}<input type="number" min={1} max={max} value={form[k][i]} onChange={e => set(k, i, e.target.value)} /></label>)}
        </fieldset>)}
      </div>
      <div className="actions">
        <span>{valid ? `추가 대상 ${count.toLocaleString()}실 (호수 = 층 × 100 + 호)` : '시작과 끝 값을 확인하세요'}</span>
        <button className="add" onClick={add} disabled={!loaded || !valid}>+ 객실 추가</button>
      </div>
    </section>
    <h2 style={{ marginBottom: 0 }}>구성된 객실</h2>
    {rooms.length === 0 && <p>아직 객실이 없습니다.</p>}
    {dongs.map(d => <section className="box" key={d}>
      <div className="row"><h3>{dongName(d)}</h3><button className="end" onClick={() => setRooms(rooms.filter(r => r.dong !== d))}>동 삭제</button></div>
      {[...new Set(rooms.filter(r => r.dong === d).map(r => r.floor))].sort((a, b) => b - a).map(f => <div className="row" key={f} style={{ marginBottom: 8 }}>
        <b style={{ width: 48 }}>{f}층</b>
        {rooms.filter(r => r.dong === d && r.floor === f).sort((a, b) => byNumber(a.ho, b.ho)).map(r =>
          <button key={r.ho} aria-label={`${dongName(d)} ${r.ho}호 삭제`} onClick={() => setRooms(rooms.filter(x => x !== r))}>{r.ho}호 ×</button>)}
      </div>)}
    </section>)}
    <div className="actions"><span role="status">{message}</span><span>총 {rooms.length}실</span><button className="primary" onClick={save} disabled={!loaded}>저장</button></div>
  </main>
}
