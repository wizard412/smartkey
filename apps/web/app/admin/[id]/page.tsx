'use client'
import { useParams, useRouter } from 'next/navigation'
import { useRef, useState } from 'react'
import OwnerForm from '../OwnerForm'
import { api, Owner, SubHeader, useLoad } from '../../lib'

export default function Edit() {
  const { id } = useParams<{ id: string }>()
  const { data, error } = useLoad<Owner>(`/owners/${id}`)
  const router = useRouter()
  const dialog = useRef<HTMLDialogElement>(null)
  const [typed, setTyped] = useState('')
  const [failed, setFailed] = useState('')
  async function remove() {
    try { await api(`/owners/${id}`, 'DELETE'); router.push('/admin') }
    catch (x) { setFailed((x as Error).message) }
  }
  return <main><SubHeader id={id} suffix="" /><h1>Property 정보 수정</h1>
    {error && <p className="error">{error}</p>}
    {data && String(data.id) === id && <OwnerForm key={data.id} owner={data} onSaved={() => {}} />}
    {data && String(data.id) === id && <>
      <section className="box danger">
        <div><b>Property 삭제</b><br /><small>사업 종료 시 사용합니다. 객실과 계정이 함께 삭제됩니다.</small></div>
        <button className="end" onClick={() => { setTyped(''); setFailed(''); dialog.current?.showModal() }}>삭제</button>
      </section>
      <dialog ref={dialog} aria-labelledby="del">
        <h2 id="del">정말로 삭제하시겠습니까?</h2>
        <p><b>{data.property_name}</b>의 객실 {data.rooms}실과 로그인 계정이 삭제되며 되돌릴 수 없습니다.</p>
        <label>확인을 위해 Property name을 입력하세요<input value={typed} onChange={e => setTyped(e.target.value)} /></label>
        {failed && <p role="alert" className="error">{failed}</p>}
        <div className="row" style={{ marginTop: 12 }}>
          <button className="end" autoFocus onClick={() => dialog.current?.close()}>취소</button>
          <button className="delete" disabled={typed.trim() !== data.property_name} onClick={remove}>삭제</button>
        </div>
      </dialog>
    </>}
  </main>
}
