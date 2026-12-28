import './globals.css'
import AppHeader from './AppHeader'
export const metadata = { title: 'SmartKey' }
export default function Layout({ children }: { children: React.ReactNode }) {
  return <html lang="ko"><body><AppHeader />{children}</body></html>
}
