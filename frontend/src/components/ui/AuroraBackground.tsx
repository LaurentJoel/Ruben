import { motion, useReducedMotion } from 'framer-motion'

/**
 * Fond "aurora" : nappes de couleur qui dérivent lentement derrière le hero.
 * Signature premium façon 21st.dev, teintée à la palette RUBEN (pin + soin + or).
 */
export function AuroraBackground() {
  const reduce = useReducedMotion()
  const blobs = [
    { c: 'rgba(47,163,124,0.55)', x: '-10%', y: '-15%', s: 520, d: 0 },
    { c: 'rgba(240,178,74,0.40)', x: '55%', y: '10%', s: 460, d: 3 },
    { c: 'rgba(20,73,60,0.65)', x: '20%', y: '55%', s: 560, d: 6 },
  ]
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden>
      {blobs.map((b, i) => (
        <motion.div
          key={i}
          className="absolute rounded-full blur-[70px]"
          style={{ left: b.x, top: b.y, width: b.s, height: b.s, background: b.c }}
          animate={reduce ? undefined : { x: [0, 40, -30, 0], y: [0, -30, 40, 0], scale: [1, 1.12, 0.95, 1] }}
          transition={{ duration: 22, delay: b.d, repeat: Infinity, ease: 'easeInOut' }}
        />
      ))}
      <div className="absolute inset-0 bg-[radial-gradient(120%_120%_at_0%_0%,transparent_40%,rgba(11,44,37,0.6))]" />
    </div>
  )
}
