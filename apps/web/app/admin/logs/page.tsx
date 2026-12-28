'use client'
import Link from 'next/link'
import { useLoad } from '../../lib'

type Log = { id: number; created_at: string; property_name: string; channel: string; target: string; status: string; detail: string }

export default function Logs() {
  const { data, error } = useLoad<Log[]>('/logs')
  return <main><div><Link href="/admin">← Property 현황</Link></div><h1>발송·접속 로그</h1>
    {error && <p role="alert" className="error">{error}</p>}
    <div className="box"><table>
      <thead><tr>{['일시', 'Property name', '구분', '대상', '결과', '비고'].map(h => <th key={h}>{h}</th>)}</tr></thead>
      <tbody>{data?.map(x => <tr key={x.id}><td>{new Date(x.created_at).toLocaleString('ko-KR')}</td><td>{x.property_name}</td><td>{x.channel}</td><td>{x.target}</td><td>{x.status}</td><td>{x.detail}</td></tr>)}</tbody>
    </table>{data?.length === 0 && <p>로그가 없습니다.</p>}</div>
  </main>
}
