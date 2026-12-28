'use client'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api } from '../../lib'
import { addDays, byNumber, dongName, Res, ResCard, ResForm, useRooms } from '../common'

const DAY = 86400000
export default function Calendar() {
  const { data, error, setError, run } = useRooms()
  const [start, setStart] = useState('')
  const [list, setList] = useState<Res[]>([])
  const [pick, setPick] = useState<{ room: number; res?: number }>()
  const dialog = useRef<HTMLDialogElement>(null)
  const from = start || data?.today
  const load = useCallback(() => { if (from) api(`/my/timeline?start=${from}`).then(setList).catch(e => setError(e.message)) }, [from, setError])
  useEffect(load, [load, data])
  if (!data || !from) return <main>{error || '불러오는 중…'}</main>
  const days = Array.from({ length: 14 }, (_, i) => addDays(from, i))
  const col = (d: string) => Math.round((Date.parse(d.slice(0, 10)) - Date.parse(from)) / DAY)
  const rooms = [...data.rooms].sort((a, b) => byNumber(a.dong + '-' + a.ho, b.dong + '-' + b.ho))
  const chosen = list.find(r => r.id === pick?.res)
  const show = (room: number, res?: number) => { setError(''); setPick({ room, res }); dialog.current?.showModal() }
  return <main style={{ maxWidth: 1400 }}>
    <div className="row"><h1>예약판</h1>
      <button className="end" onClick={() => setStart(addDays(from, -7))}>← 1주</button>
      <button onClick={() => setStart('')}>오늘</button>
      <button onClick={() => setStart(addDays(from, 7))}>1주 →</button></div>
    <p style={{ margin: 0 }}>빈 날짜를 누르면 새 예약, 예약 막대를 누르면 상세 화면이 열립니다.</p>
    <div className="box"><div className="timeline">
      <div className="tl-row"><b>객실</b>{days.map(d => <span key={d} className="tl-head">{d.slice(5).replace('-', '/')}</span>)}</div>
      {rooms.map(room => <div className="tl-row" key={room.id}>
        <b>{dongName(room.dong)} {room.ho}</b>
        {days.map((d, i) => <button key={d} className="tl-cell" style={{ gridColumn: i + 2 }} aria-label={`${room.ho}호 ${d} 새 예약`} disabled={d < data.today} onClick={() => show(room.id)} />)}
        {list.filter(r => r.room_id === room.id).map(r => {
          const a = Math.max(col(r.check_in), 0), b = Math.min(Math.max(col(r.check_out), col(r.check_in) + 1), 14)
          return b > a && <button key={r.id} className={`tl-bar ${r.status}`} style={{ gridColumn: `${a + 2} / ${b + 2}` }} onClick={() => show(room.id, r.id)}>{r.guest_name}</button>
        })}
      </div>)}
    </div></div>
    <dialog ref={dialog} onClose={() => setPick(undefined)} style={{ width: 420 }}>
      <div className="row"><h2 style={{ margin: 0 }}>{data.rooms.find(r => r.id === pick?.room)?.ho}호</h2><button className="end" onClick={() => dialog.current?.close()}>닫기</button></div>
      {error && <p role="alert" className="error">{error}</p>}
      {chosen ? <ResCard data={data} res={chosen} run={run} /> : pick && !pick.res &&
        <ResForm key={pick.room} data={data} roomId={pick.room} run={run} onDone={() => dialog.current?.close()} />}
    </dialog>
  </main>
}
