'use client'
import Link from 'next/link'
import { useState } from 'react'
import { api } from '../../lib'

export default function Settings() {
  const [message, setMessage] = useState('')
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = e.currentTarget
    const { current, next, again } = Object.fromEntries(new FormData(form))
    if (next !== again) { setMessage('새 비밀번호가 서로 다릅니다'); return }
    try { await api('/my/password', 'POST', { current, new: next }); form.reset(); setMessage('비밀번호를 변경했습니다') }
    catch (x) { setMessage((x as Error).message) }
  }
  return <main style={{ maxWidth: 420 }}><div><Link href="/rooms">← 객실 현황</Link></div><h1>환경설정</h1>
    <form method="post" className="box" onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
      <h2 style={{ margin: 0 }}>비밀번호 변경</h2>
      <label>현재 비밀번호<input name="current" type="password" required /></label>
      <label>새 비밀번호 (4자 이상)<input name="next" type="password" minLength={4} required /></label>
      <label>새 비밀번호 확인<input name="again" type="password" minLength={4} required /></label>
      <button className="primary">변경</button>
      <p role="status">{message}</p>
    </form>
  </main>
}
