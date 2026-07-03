import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { useApi } from '../api/context'
import { Logo } from '../components/ui/Logo'
import { Button } from '../components/ui/button'

export function LoginModal({ onClose }: { onClose: () => void }) {
  const api = useApi()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true); setError(null)
    try {
      const res = await api.auth.login(email, password)
      onClose()
      navigate(res.role === 'super_admin' ? '/admin' : '/etablissement')
    } catch (err: any) {
      setError(err?.response?.data?.detail ?? 'Email ou mot de passe incorrect')
    } finally {
      setLoading(false)
    }
  }

  return (
    <motion.div className="modal-backdrop" onClick={onClose}
      initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.18 }}>
      <motion.div className="modal" onClick={(e) => e.stopPropagation()} role="dialog" aria-modal="true"
        initial={{ opacity: 0, y: 18, scale: 0.97 }} animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ type: 'spring', stiffness: 320, damping: 26 }}>
        <button className="modal-close" onClick={onClose} aria-label="Fermer">✕</button>
        <div className="modal-brand"><Logo size={30} /></div>
        <h2 className="modal-title">Espace professionnel</h2>
        <p className="modal-sub">Responsables d'établissement et administration.</p>

        {error && <div className="modal-error" role="alert">{error}</div>}

        <form onSubmit={submit}>
          <label className="field">
            <span>Email</span>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoFocus required />
          </label>
          <label className="field">
            <span>Mot de passe</span>
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          <Button type="submit" variant="primary" className="modal-submit w-full" disabled={loading}>
            {loading ? 'Connexion…' : 'Se connecter'}
          </Button>
        </form>
      </motion.div>
    </motion.div>
  )
}
