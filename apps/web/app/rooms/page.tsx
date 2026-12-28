'use client'
import { useState } from 'react'
import { api } from '../lib'
import { byNumber, dongName, ResCard, ResForm, useRooms, when } from './common'

const mask = (n: string) => n.length < 2 ? n : n[0] + '*' + n.slice(2)
const tone: Record<string, string> = { 공실: 'room', 예약: 'room reserved', 재실: 'room occupied' }

export default function OwnerRooms() {
  const { data, error, setError, run } = useRooms()
  const [picked, setPicked] = useState('')
  const [selected, setSelected] = useState<number>()
  const dongs = [...new Set(data?.rooms.map(r => r.dong))].sort(byNumber)
  const dong = picked || dongs[0]
  const shown = data?.rooms.filter(r => r.dong === dong) ?? []
  const room = data?.rooms.find(r => r.id === selected)
  const count = (s: string) => data?.rooms.filter(r => r.status === s).length
  return <main>
    <div className="row"><h1>{data?.property_name} 객실 현황</h1>
      <button className="end" aria-label="환경설정" title="환경설정" onClick={() => location.href = '/rooms/settings'}>⚙</button>
      <button onClick={() => api('/logout', 'POST').then(() => location.href = '/')}>로그아웃</button></div>
    {data && !data.pms && <p style={{ margin: 0 }}>예약은 외부 PMS에서 관리합니다. (PMS 연동 전이라 예약 정보는 표시되지 않습니다.)</p>}
    {data && <div className="row">{[['총 객실', data.rooms.length], ['재실', count('재실')], ['예약', count('예약')], ['공실', count('공실')], ['청소 필요', data.rooms.filter(r => r.cleaning === '필요').length]].map(([l, n]) => <div className="stat" key={l}>{l}<b>{n}</b></div>)}</div>}
    <div className="row">{dongs.map(d => <button key={d} aria-pressed={d === dong} className={d === dong ? 'primary' : ''} onClick={() => { setPicked(d); setSelected(undefined) }}>{dongName(d)}</button>)}</div>
    {data?.rooms.some(r => r.lock?.warnings.length) && <div role="alert" className="alert">⚠ 입실 전 확인: {data.rooms.filter(r => r.lock?.warnings.length).map(r => `${dongName(r.dong)} ${r.ho}호 ${r.lock!.warnings.join(', ')}`).join(' · ')}</div>}
    <div className="split">
      <div className="floors">{[...new Set(shown.map(r => r.floor))].sort((a, b) => b - a).map(f => <section key={f}>
        <h2 style={{ margin: '0 0 8px' }}>{f}층</h2>
        <div className="cards">{shown.filter(r => r.floor === f).sort((a, b) => byNumber(a.ho, b.ho)).map(r => {
          const x = r.reservations[0]
          return <button className={tone[r.status] + (r.id === selected ? ' selected' : '')} key={r.id} onClick={() => { setSelected(r.id); setError('') }}>
            <span className="row"><strong>{r.ho}호</strong><b className="end">{r.status}</b></span>
            <span>{data?.role === 'housekeeping' ? '' : x ? `${mask(x.guest_name)} · ${x.status === 'checked_in' ? when(x.check_out) + ' 퇴실' : when(x.check_in) + ' 입실'}` : '예약 없음'}</span>
            <span className={r.cleaning === '완료' ? '' : 'badge'}>청소 {r.cleaning}</span>
            <small>{data?.types.find(t => t.id === r.type_id)?.name ?? '유형 미지정'} </small>
            {!r.lock ? <small>도어록 미등록</small> : <small className={r.lock.online && !r.lock.warnings.length ? 'ok' : 'error'}>{r.lock.online ? '● 도어록 연결' : '▲ 도어록 끊김'} · 배터리 {r.lock.battery ?? '—'}{r.lock.battery !== null && '%'}</small>}
          </button>
        })}</div>
      </section>)}</div>
      {room && <aside className="box panel" aria-label={`${room.ho}호 상세`}>
        <div className="row"><h2 style={{ margin: 0 }}>{room.ho}호 · {room.status}</h2><button className="end" onClick={() => setSelected(undefined)}>닫기</button></div>
        {error && <p role="alert" className="error">{error}</p>}
        <label>청소 상태<select value={room.cleaning} onChange={e => run(`/my/rooms/${room.id}/cleaning`, 'PUT', { cleaning: e.target.value })}>{['완료', '필요', '진행중'].map(v => <option key={v}>{v}</option>)}</select></label>
        {data?.pms && data.role !== 'housekeeping' && <>
          {room.reservations.map(x => <ResCard key={x.id} data={data} res={x} run={run} />)}
          <h3 style={{ margin: 0 }}>새 예약</h3>
          <ResForm key={room.id} data={data} roomId={room.id} run={run} />
        </>}
      </aside>}
    </div>
    {error && !room && <p role="alert" className="error">{error}</p>}
  </main>
}
