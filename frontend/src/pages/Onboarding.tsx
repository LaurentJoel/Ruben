import { useState } from 'react'
import type { User } from '../types'
import { useApi } from '../api/context'
import { Logo } from '../components/ui/Logo'
import { AuroraBackground } from '../components/ui/AuroraBackground'
import { ShimmerText } from '../components/ui/ShimmerText'
import { Stagger, FadeIn } from '../components/ui/motion'
import { Button } from '../components/ui/button'

const ARRONDISSEMENTS = [
  'Yaoundé I', 'Yaoundé II', 'Yaoundé III', 'Yaoundé IV', 'Yaoundé V', 'Yaoundé VI', 'Yaoundé VII',
  'Douala I', 'Douala II', 'Douala III', 'Douala IV', 'Douala V',
  'Bafoussam', 'Garoua', 'Bamenda', 'Maroua', 'Ngaoundéré', 'Bertoua', 'Ebolowa', 'Kribi',
]

export function Onboarding({ onReady }: { onReady: (u: User) => void }) {
  const api = useApi()
  const [prenom, setPrenom] = useState('')
  const [age, setAge] = useState('')
  const [arr, setArr] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const ageNum = Number(age)
  const valid = prenom.trim() !== '' && age !== '' && ageNum >= 0 && ageNum <= 120 && arr !== ''

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!valid) return
    setLoading(true); setError(null)
    try {
      const user = await api.session.createUser(prenom.trim(), ageNum, arr)
      onReady(user)
    } catch {
      setError('Un problème est survenu. Réessayez dans un instant.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="onboarding">
      <aside className="onboarding-hero">
        <AuroraBackground />
        <div className="onboarding-hero-top" style={{ position: 'relative', zIndex: 1 }}>
          <Logo size={38} mono />
        </div>
        <div className="onboarding-hero-body">
          <FadeIn>
            <p className="onboarding-kicker">Orientation médicale · Cameroun</p>
          </FadeIn>
          <FadeIn delay={0.08}>
            <h1 className="onboarding-title">
              Décrivez ce que vous ressentez.<br />
              <ShimmerText className="onboarding-title-accent">
                On vous oriente vers le bon soin.
              </ShimmerText>
            </h1>
          </FadeIn>
          <FadeIn delay={0.16}>
            <p className="onboarding-lede">
              RUBEN comprend vos symptômes, vous pose quelques questions, puis vous indique la
              spécialité utile et l'établissement le plus proche qui peut vous recevoir.
            </p>
          </FadeIn>
          <Stagger className="onboarding-points">
            {['Comprend le langage de tous les jours',
              'Trouve médicaments, hôpitaux et services près de vous',
              'Une orientation, jamais un remplacement du médecin'].map((t) => (
              <Stagger.Item key={t}>
                <div className="onboarding-point"><span>◈</span> {t}</div>
              </Stagger.Item>
            ))}
          </Stagger>
        </div>
        <p className="onboarding-hero-foot">Vos données de santé restent confidentielles.</p>
      </aside>

      <main className="onboarding-form-wrap">
        <form className="onboarding-form" onSubmit={submit}>
          <p className="eyebrow">Pour commencer</p>
          <h2 className="onboarding-form-title">Faisons connaissance</h2>
          <p className="onboarding-form-sub">Trois informations, aucun mot de passe.</p>

          {error && <div className="onboarding-error" role="alert">{error}</div>}

          <label className="field">
            <span>Votre prénom</span>
            <input value={prenom} onChange={(e) => setPrenom(e.target.value)}
                   placeholder="Comment vous appelez-vous ?" autoFocus />
          </label>

          <label className="field">
            <span>Votre âge</span>
            <input type="number" min={0} max={120} value={age}
                   onChange={(e) => setAge(e.target.value)} placeholder="ex. 29" />
          </label>

          <label className="field">
            <span>Votre arrondissement</span>
            <select value={arr} onChange={(e) => setArr(e.target.value)}>
              <option value="">Sélectionnez votre zone</option>
              {ARRONDISSEMENTS.map((a) => <option key={a} value={a}>{a}</option>)}
            </select>
          </label>

          <Button type="submit" variant="accent" size="lg" shine
                  className="onboarding-submit w-full" disabled={!valid || loading}>
            {loading ? 'Un instant…' : 'Commencer'}
          </Button>
          <p className="onboarding-legal">
            Responsable d'un établissement de santé ? Appuyez sur <kbd>Ctrl</kbd>+<kbd>5</kbd> pour vous connecter.
          </p>
        </form>
      </main>
    </div>
  )
}
