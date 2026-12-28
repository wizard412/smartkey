'use client'
import { useCallback, useEffect, useState } from 'react'
import { api } from '../../lib'
import { byNumber, dongName, useRooms } from '../common'

type Staff = { id: number; name: string; email: string; role: string }
export default function Manage() {
  const { data, error, run } = useRooms()
  const [staff, setStaff] = useState<Staff[]>([])
  const load = useCallback(() => api('/my/staff').then(setStaff).catch(() => {}), [])
  useEffect(() => { load() }, [load])
  async function add(e: React.FormEvent<HTMLFormElement>, path: string) {
    e.preventDefault()
    const form = e.currentTarget
    if (await run(path, 'POST', Object.fromEntries(new FormData(form)))) { form.reset(); load() }
  }
  return <main><h1>객실 유형 · 직원</h1>
    {error && <p role="alert" className="error">{error}</p>}
    <section className="box"><h2>객실 유형</h2>
      <form className="row" onSubmit={e => add(e, '/my/types')}>
        <label>유형 이름<input name="name" required maxLength={30} /></label>
        <label>정원<input name="capacity" type="number" min={1} max={30} defaultValue={2} required /></label>
        <button className="primary">유형 추가</button></form>
      <div className="cards" style={{ marginTop: 12 }}>{[...data?.rooms ?? []].sort((a, b) => byNumber(a.dong + '-' + a.ho, b.dong + '-' + b.ho)).map(r =>
        <label key={r.id}>{dongName(r.dong)} {r.ho}호<select value={r.type_id ?? ''} onChange={e => run(`/my/rooms/${r.id}/type`, 'PUT', { type_id: e.target.value ? Number(e.target.value) : null })}>
          <option value="">미지정</option>{data?.types.map(t => <option key={t.id} value={t.id}>{t.name} ({t.capacity}인)</option>)}</select></label>)}</div>
    </section>
    <section className="box"><h2>직원 계정</h2>
      <form className="row" method="post" onSubmit={e => add(e, '/my/staff')}>
        <label>이름<input name="name" required /></label><label>이메일<input name="email" type="email" required /></label>
        <label>임시 비밀번호<input name="password" type="password" minLength={4} required /></label>
        <label>권한<select name="role"><option value="front">프런트 (예약·청소)</option><option value="housekeeping">청소 (청소 상태만)</option></select></label>
        <button className="primary">직원 추가</button></form>
      {staff.map(u => <div className="row" key={u.id} style={{ marginTop: 8 }}><span>{u.name} · {u.email} · {u.role === 'front' ? '프런트' : '청소'}</span>
        <button className="end" onClick={async () => { if (confirm(`${u.name} 계정을 삭제할까요?`) && await run(`/my/staff/${u.id}`, 'DELETE')) load() }}>삭제</button></div>)}
    </section>
  </main>
}
