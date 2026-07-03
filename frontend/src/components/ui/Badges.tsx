import type { Severite, Availability } from '../../types'

const SEV: Record<Severite, { label: string; fg: string; bg: string }> = {
  critique: { label: 'Critique', fg: 'var(--sev-critique)', bg: 'var(--sev-critique-bg)' },
  eleve: { label: 'Élevé', fg: 'var(--sev-eleve)', bg: 'var(--sev-eleve-bg)' },
  modere: { label: 'Modéré', fg: 'var(--sev-modere)', bg: 'var(--sev-modere-bg)' },
  faible: { label: 'Faible', fg: 'var(--sev-faible)', bg: 'var(--sev-faible-bg)' },
}

export function SeverityBadge({ severite }: { severite: Severite }) {
  const s = SEV[severite]
  return (
    <span className="mono" style={{
      display: 'inline-flex', alignItems: 'center', gap: 7, padding: '5px 12px',
      borderRadius: 'var(--r-pill)', background: s.bg, color: s.fg,
      fontSize: 12, fontWeight: 600, textTransform: 'uppercase', letterSpacing: '.08em',
    }}>
      <span style={{ width: 8, height: 8, borderRadius: '50%', background: s.fg }} />
      {s.label}
    </span>
  )
}

const AVAIL: Record<Availability, { label: string; color: string }> = {
  disponible: { label: 'Disponible', color: 'var(--avail-ok)' },
  stock_faible: { label: 'Stock faible', color: 'var(--avail-low)' },
  indisponible: { label: 'Indisponible', color: 'var(--avail-none)' },
}

export function AvailabilityBadge({ value }: { value: Availability }) {
  const a = AVAIL[value]
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 7, fontWeight: 600,
      fontSize: 13, color: a.color,
    }}>
      <span style={{ width: 9, height: 9, borderRadius: '50%', background: a.color }} />
      {a.label}
    </span>
  )
}
