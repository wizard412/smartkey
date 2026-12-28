'use client'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { api, tenant } from './lib'

export default function Login() {
  const router = useRouter()
  const [error, setError] = useState('')
  const [isOwner, setIsOwner] = useState<boolean>()
  useEffect(() => setIsOwner(!!tenant()), [])
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    try {
      const u = await api('/login', 'POST', Object.fromEntries(new FormData(e.currentTarget)))
      router.push(u.role === 'solution_admin' ? '/admin' : '/rooms')
    } catch (x) { setError((x as Error).message) }
  }
  if (isOwner === undefined) return null
  const test = !isOwner && process.env.NEXT_PUBLIC_TEST_MODE !== '0'
  return <main className="login"><h1 style={{ fontSize: 24, whiteSpace: 'nowrap' }}>{isOwner ? 'Property Owner 로그인' : 'SmartKey Admin 로그인'}</h1>
    <form method="post" onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
      <label>이메일<input name="email" type="email" required defaultValue={test ? 'admin@example.com' : ''} /></label>
      <label>비밀번호<input name="password" type="password" required defaultValue={test ? '1234' : ''} /></label>
      <button className="primary">로그인</button>
      {error && <p role="alert" className="error">{error}</p>}
    </form></main>
}
