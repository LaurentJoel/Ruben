import { useEffect } from 'react'
import { animate, useMotionValue, useTransform, motion, useReducedMotion } from 'framer-motion'

/** Compteur qui s'incrémente en douceur jusqu'à `value` (flourish dashboard). */
export function AnimatedNumber({ value, duration = 1.1 }: { value: number; duration?: number }) {
  const reduce = useReducedMotion()
  const mv = useMotionValue(0)
  const rounded = useTransform(mv, (v) => Math.round(v).toLocaleString('fr-FR'))

  useEffect(() => {
    if (reduce) { mv.set(value); return }
    const controls = animate(mv, value, { duration, ease: [0.16, 1, 0.3, 1] })
    return controls.stop
  }, [value, duration, reduce, mv])

  return <motion.span>{rounded}</motion.span>
}
