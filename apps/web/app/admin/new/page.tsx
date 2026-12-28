'use client'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import OwnerForm from '../OwnerForm'

export default function New() {
  const router = useRouter()
  return <main><div><Link href="/admin">← Property 현황</Link></div><h1>Property 신규등록</h1>
    <OwnerForm onSaved={() => router.push('/admin')} />
  </main>
}
