'use client'
import { useState } from 'react'
import { api, Owner } from '../lib'

export default function OwnerForm({ owner, onSaved }: { owner?: Owner; onSaved: (o: Owner) => void }) {
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const f = new FormData(e.currentTarget)
    setBusy(true); setMessage('')
    try {
      onSaved(await api(owner ? `/owners/${owner.id}` : '/owners', owner ? 'PUT' : 'POST', { ...Object.fromEntries(f), pms: f.has('pms') }))
      setMessage('저장했습니다')
    } catch (x) { setMessage((x as Error).message) }
    setBusy(false)
  }
  const fields = [['property_name', 'Property name', 'text'], ['owner_name', 'Property owner name', 'text'], ['phone', '전화번호', 'tel'], ['email', '이메일', 'email']] as const
  return <form className="box" onSubmit={submit} style={{ display: 'grid', gap: 12, maxWidth: 640 }}>
    {fields.map(([k, label, type]) => <label key={k}>{label}<input name={k} type={type} required defaultValue={owner?.[k]} /></label>)}
    <label className="check"><input name="pms" type="checkbox" defaultChecked={owner?.pms} />PMS 제공 (객실 카드에서 예약 가능)</label>
    <button className="primary" disabled={busy} style={{ justifySelf: 'start', minWidth: 120 }}>{owner ? '저장' : '등록'}</button>
    <p role="status">{message}</p>
  </form>
}
