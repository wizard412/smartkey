'use client'
import { useEffect, useRef, useState } from 'react'
import { api } from '../lib'

export default function Enter() {
  const [error, setError] = useState('')
  const done = useRef(false)
  useEffect(() => {
    if (done.current) return
    done.current = true
    const ticket = location.hash.slice(1)
    history.replaceState(null, '', '/enter')
    api('/enter', 'POST', { ticket }).then(() => location.replace('/rooms')).catch(e => setError(e.message))
  }, [])
  return <main><p role="status">{error || '접속 중…'}</p></main>
}
