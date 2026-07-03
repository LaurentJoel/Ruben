import { useState } from 'react'
import type { DiscussionSummary, User } from '../../types'
import { Logo } from '../ui/Logo'

interface Props {
  user: User
  active: DiscussionSummary[]
  archived: DiscussionSummary[]
  currentId: string | null
  onSelect: (id: string) => void
  onNew: () => void
  onReactivate: (id: string) => void
}

export function Sidebar({ user, active, archived, currentId, onSelect, onNew, onReactivate }: Props) {
  const [tab, setTab] = useState<'active' | 'archivee'>('active')
  const list = tab === 'active' ? active : archived

  return (
    <aside className="sidebar">
      <div className="sidebar-top">
        <Logo size={28} />
      </div>

      <button className="sidebar-new" onClick={onNew}>
        <span>＋</span> Nouvelle discussion
      </button>

      <div className="sidebar-tabs">
        <button className={tab === 'active' ? 'is-on' : ''} onClick={() => setTab('active')}>
          Discussions
        </button>
        <button className={tab === 'archivee' ? 'is-on' : ''} onClick={() => setTab('archivee')}>
          Archives
        </button>
      </div>

      <nav className="sidebar-list">
        {list.length === 0 && (
          <p className="sidebar-empty">
            {tab === 'active' ? 'Aucune discussion. Commencez-en une nouvelle.' : 'Aucune archive.'}
          </p>
        )}
        {list.map((d) => (
          <div key={d.id} className={`sidebar-item ${d.id === currentId ? 'is-current' : ''}`}>
            <button className="sidebar-item-main" onClick={() => onSelect(d.id)}>
              <span className="sidebar-item-title">{d.titre || 'Nouvelle discussion'}</span>
              {d.apercu && <span className="sidebar-item-preview">{d.apercu}</span>}
            </button>
            {tab === 'archivee' && (
              <button className="sidebar-item-action" onClick={() => onReactivate(d.id)}>Réactiver</button>
            )}
          </div>
        ))}
      </nav>

      <div className="sidebar-user">
        <div className="sidebar-avatar">{user.prenom.charAt(0).toUpperCase()}</div>
        <div className="sidebar-user-meta">
          <span className="sidebar-user-name">{user.prenom}</span>
          <span className="sidebar-user-sub">{user.arrondissement}</span>
        </div>
      </div>
    </aside>
  )
}
