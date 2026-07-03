import * as React from 'react'
import { motion, useReducedMotion, type Variants } from 'framer-motion'

const EASE = [0.16, 1, 0.3, 1] as const

/** Entrée douce, respecte prefers-reduced-motion. */
export function FadeIn({
  children, y = 16, delay = 0, className,
}: { children: React.ReactNode; y?: number; delay?: number; className?: string }) {
  const reduce = useReducedMotion()
  return (
    <motion.div
      className={className}
      initial={reduce ? { opacity: 0 } : { opacity: 0, y }}
      animate={reduce ? { opacity: 1 } : { opacity: 1, y: 0 }}
      transition={{ duration: 0.55, ease: EASE, delay }}
    >
      {children}
    </motion.div>
  )
}

/** Conteneur à révélation échelonnée : chaque enfant <Stagger.Item> arrive à la suite. */
const container: Variants = { hidden: {}, show: { transition: { staggerChildren: 0.09 } } }
const itemV: Variants = {
  hidden: { opacity: 0, y: 14 },
  show: { opacity: 1, y: 0, transition: { duration: 0.5, ease: EASE } },
}

export function Stagger({ children, className }: { children: React.ReactNode; className?: string }) {
  const reduce = useReducedMotion()
  if (reduce) return <div className={className}>{children}</div>
  return (
    <motion.div className={className} variants={container} initial="hidden" animate="show">
      {children}
    </motion.div>
  )
}
Stagger.Item = function Item({ children, className }: { children: React.ReactNode; className?: string }) {
  return <motion.div className={className} variants={itemV}>{children}</motion.div>
}
