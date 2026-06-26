import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { login, changePassword } from '../../api/authApi'

export function LoginPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [mustChange, setMustChange] = useState(false)
  const [newPwd, setNewPwd] = useState('')
  const [confirmPwd, setConfirmPwd] = useState('')

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setIsLoading(true)
    setError(null)
    try {
      const res = await login(email, password)
      if (res.must_change_password) {
        setMustChange(true)
      } else {
        navigate('/dashboard')
      }
    } catch {
      setError('Identifiants incorrects')
    } finally {
      setIsLoading(false)
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    if (newPwd !== confirmPwd) {
      setError('Les mots de passe ne correspondent pas')
      return
    }
    setIsLoading(true)
    setError(null)
    try {
      await changePassword(password, newPwd)
      navigate('/dashboard')
    } catch {
      setError('Erreur lors du changement de mot de passe')
    } finally {
      setIsLoading(false)
    }
  }

  if (mustChange) {
    return (
      <div className="login-page">
        <h2>Changement de mot de passe requis</h2>
        {error && <p className="error">{error}</p>}
        <form onSubmit={handleChangePassword}>
          <input
            type="password"
            placeholder="Nouveau mot de passe (min. 8 caractères)"
            value={newPwd}
            onChange={(e) => setNewPwd(e.target.value)}
            minLength={8}
            required
          />
          <input
            type="password"
            placeholder="Confirmer le mot de passe"
            value={confirmPwd}
            onChange={(e) => setConfirmPwd(e.target.value)}
            required
          />
          <button type="submit" disabled={isLoading}>
            Valider
          </button>
        </form>
      </div>
    )
  }

  return (
    <div className="login-page">
      <h2>Connexion Responsable</h2>
      {error && <p className="error">{error}</p>}
      <form onSubmit={handleLogin}>
        <input
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <input
          type="password"
          placeholder="Mot de passe"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        <button type="submit" disabled={isLoading}>
          {isLoading ? 'Connexion...' : 'Se connecter'}
        </button>
      </form>
    </div>
  )
}
