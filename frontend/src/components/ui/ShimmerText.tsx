import type { ReactNode } from 'react'
import { motion, useAnimationFrame, useMotionValue, useTransform, useReducedMotion } from 'framer-motion'

/** Texte à dégradé animé (shimmer) — pour l'accent du titre hero. */
export function ShimmerText({ children, className }: { children: ReactNode; className?: string }) {
  const reduce = useReducedMotion()
  const progress = useMotionValue(0)

  useAnimationFrame((time) => {
    if (reduce) return
    const dur = 6000
    const cycle = time % (dur * 2)
    progress.set(cycle < dur ? (cycle / dur) * 100 : 100 - ((cycle - dur) / dur) * 100)
  })

  const backgroundPosition = useTransform(progress, (p) => `${p}% 50%`)

  return (
    <motion.span
      className={className}
      style={{
        backgroundImage: 'linear-gradient(100deg, #F0B24A 0%, #43BE93 40%, #F0B24A 70%, #43BE93 100%)',
        backgroundSize: '300% 100%',
        backgroundPosition,
        WebkitBackgroundClip: 'text',
        backgroundClip: 'text',
        color: 'transparent',
      }}
    >
      {children}
    </motion.span>
  )
}
