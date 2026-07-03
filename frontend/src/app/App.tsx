import { useEffect, useState } from 'react'
import { Routes, Route } from 'react-router-dom'
import { useSession } from '../hooks/useSession'
import { Onboarding } from '../pages/Onboarding'
import { ChatPage } from '../pages/ChatPage'
import { LoginModal } from '../pages/LoginModal'
import { EtsDashboard } from '../pages/EtsDashboard'
import { AdminDashboard } from '../pages/AdminDashboard'

function Home() {
  const { user, loading, save } = useSession()
  const [showLogin, setShowLogin] = useState(false)

  // Raccourci Ctrl+5 → espace professionnel (spec B.2)
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.key === '5') { e.preventDefault(); setShowLogin(true) }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  if (loading) return <div style={{ display: 'grid', placeItems: 'center', height: '100vh' }}>…</div>

  return (
    <>
      {user ? <ChatPage user={user} /> : <Onboarding onReady={save} />}
      {showLogin && <LoginModal onClose={() => setShowLogin(false)} />}
    </>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/etablissement" element={<EtsDashboard />} />
      <Route path="/admin" element={<AdminDashboard />} />
    </Routes>
  )
}
