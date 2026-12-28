'use client'
import { useParams } from 'next/navigation'
import { useCallback, useEffect, useState } from 'react'
import { api, SubHeader } from '../../../lib'

type Lock = { device_id: string; online: boolean; battery: number | null; warnings: string[] }
type Data = { rooms: { id: number; dong: string; floor: number; ho: string; lock: Lock | null }[]; discovered: string[]; broker: boolean }

export default function Locks() {
  const { id } = useParams<{ id: string }>()
  const [data, setData] = useState<Data>()
  const [message, setMessage] = useState('')
  const [onlyEmpty, setOnlyEmpty] = useState(false)
  const load = useCallback(() => api(`/owners/${id}/locks`).then(setData).catch(e => setMessage(e.message)), [id])
  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t) }, [load])
  async function run(rid: number, path: string, method: string, body?: unknown) {
    setMessage('처리 중…')
    try {
      const r = await api(`/owners/${id}/rooms/${rid}/lock${path}`, method, body)
      setMessage(r.result ? `연결 확인 결과: ${r.result === 'ok' ? '정상' : r.result}` : '처리했습니다')
      load()
    } catch (e) { setMessage((e as Error).message) }
  }
  const done = data?.rooms.filter(r => r.lock).length ?? 0
  return <main><SubHeader id={id} suffix="/locks" /><h1>스마트락 등록</h1>
    <div className="row"><b>등록 {done} / {data?.rooms.length ?? 0}실</b>
      <label className="check"><input type="checkbox" checked={onlyEmpty} onChange={e => setOnlyEmpty(e.target.checked)} />미등록만 보기</label>
      <span className="end">검색된 미등록 기기 {data?.discovered.length ?? 0}대</span></div>
    {data && !data.broker && <p role="alert" className="error">MQTT broker에 연결되지 않았습니다.</p>}
    <p role="status" style={{ margin: 0 }}>{message}</p>
    <datalist id="found">{data?.discovered.map(d => <option key={d} value={d} />)}</datalist>
    {data?.rooms.filter(r => !onlyEmpty || !r.lock).map(r => {
      const name = `${/^\d+$/.test(r.dong) ? r.dong + '동' : r.dong} ${r.ho}호`
      return <form className="box row" key={r.id} onSubmit={e => { e.preventDefault(); run(r.id, '', 'PUT', { device_id: String(new FormData(e.currentTarget).get('device_id')).trim() }) }}>
        <b style={{ width: 130 }}>{name}</b>
        {r.lock ? <>
          <code>{r.lock.device_id}</code>
          <span className={r.lock.online ? 'ok' : 'error'}>{r.lock.online ? '● 연결' : '▲ 끊김'}</span>
          <span>배터리 {r.lock.battery ?? '—'}{r.lock.battery !== null && '%'}</span>
          <button type="button" className="end" onClick={() => run(r.id, '/test', 'POST')}>연결 확인</button>
          <button type="button" onClick={() => confirm(`${name}의 스마트락을 해제할까요?`) && run(r.id, '', 'DELETE')}>해제</button>
        </> : <>
          <input name="device_id" list="found" required minLength={4} placeholder="ID 입력 또는 검색 목록에서 선택" aria-label={`${name} 스마트락 ID`} style={{ flex: '1 1 220px' }} />
          <button className="primary">등록</button>
        </>}
      </form>
    })}
    {data?.rooms.length === 0 && <p>먼저 객실을 구성하세요.</p>}
  </main>
}
