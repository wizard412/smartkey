'use client'
import { useRouter } from 'next/navigation'
import { api, Owner, useLoad } from '../lib'

const BASE = process.env.NEXT_PUBLIC_BASE_DOMAIN || 'localhost'
const ownerUrl = (slug: string) => `${location.protocol}//${slug}.${BASE}${location.port ? ':' + location.port : ''}`

export default function Dashboard() {
  const router = useRouter()
  const { data, error } = useLoad<Owner[]>('/owners')
  async function open(o: Owner) {
    const w = window.open('about:blank', '_blank')
    if (!w) { alert('팝업 차단을 해제해 주세요'); return }
    w.opener = null
    try {
      const { ticket } = await api(`/owners/${o.id}/view-ticket`, 'POST')
      w.location.href = `${ownerUrl(o.slug)}/enter#${ticket}`
    } catch (e) { w.close(); alert((e as Error).message) }
  }
  return <main>
    <div className="row"><h1>Property 현황</h1><button className="end" onClick={() => router.push('/admin/logs')}>로그보기</button><button className="primary" onClick={() => router.push('/admin/new')}>+ Property 신규등록</button></div>
    {error && <p role="alert" className="error">{error}</p>}
    <div className="box"><table>
      <thead><tr>{['Property name', 'Owner name', '연락처', 'PMS 제공', '객실 수', '스마트락 수', '월 사용료', '작업'].map(h => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{data?.map(o => <tr key={o.id}>
        <td>{process.env.NEXT_PUBLIC_TEST_MODE !== '0' ? <button className="link" title="개발 전용: 관리자 바로 접속" onClick={() => open(o)}>{o.property_name}</button> : o.property_name}</td>
        <td>{o.owner_name}</td><td>{o.phone}<br />{o.email}</td><td><span className={o.pms ? 'pill on' : 'pill'}>{o.pms ? '제공' : '미제공'}</span></td>
        <td>{o.rooms}</td><td>{o.locks}</td><td>—</td>
        <td className="work"><button onClick={() => router.push(`/admin/${o.id}`)}>정보 수정</button>{' '}<button className={o.rooms ? 'done' : 'primary'} onClick={() => router.push(`/admin/${o.id}/rooms`)}>{o.rooms ? `✓ 객실 ${o.rooms}실 · 수정` : '객실 구성'}</button>{' '}
          <button disabled={!o.rooms} className={o.rooms && o.locks === o.rooms ? 'done' : ''} title={o.rooms ? '' : '객실 구성 후 가능'} onClick={() => router.push(`/admin/${o.id}/locks`)}>{!o.rooms || !o.locks ? '스마트락 등록' : o.locks < o.rooms ? `스마트락 등록 계속 (${o.locks}/${o.rooms})` : `✓ 스마트락 ${o.locks}/${o.rooms} · 관리`}</button></td>
      </tr>)}</tbody>
    </table>{data?.length === 0 && <p>등록된 property가 없습니다.</p>}</div>
  </main>
}
