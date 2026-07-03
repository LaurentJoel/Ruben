export function Logo({ size = 34, mono = false }: { size?: number; mono?: boolean }) {
  const ring = mono ? 'currentColor' : 'var(--green-500)'
  const core = mono ? 'currentColor' : 'var(--amber-500)'
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 10 }}>
      <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden>
        <circle cx="20" cy="20" r="18" stroke={ring} strokeWidth="2.5" opacity="0.4" />
        <path d="M20 8v24M8 20h24" stroke={ring} strokeWidth="3" strokeLinecap="round" />
        <circle cx="20" cy="20" r="6" fill={core} />
      </svg>
      <span style={{
        fontFamily: 'var(--font-display)', fontWeight: 800, fontSize: size * 0.62,
        letterSpacing: '-0.03em', color: mono ? 'currentColor' : 'var(--pine-800)',
      }}>RUBEN</span>
    </span>
  )
}
