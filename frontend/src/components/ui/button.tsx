import * as React from 'react'
import { cva, type VariantProps } from 'class-variance-authority'
import { motion } from 'framer-motion'
import { cn } from '../../lib/utils'

const buttonVariants = cva(
  'relative inline-flex items-center justify-center gap-2 rounded-full font-semibold ' +
    'transition-colors focus-visible:outline-none disabled:opacity-50 disabled:pointer-events-none select-none',
  {
    variants: {
      variant: {
        primary: 'bg-pine-800 text-paper-raised hover:bg-pine-700',
        accent: 'bg-amber-500 text-pine-900 hover:bg-amber-600',
        ghost: 'bg-transparent text-pine-800 border-[1.5px] border-line-strong hover:bg-paper-sunken',
        soft: 'bg-green-500/12 text-pine-800 hover:bg-green-500/20',
      },
      size: {
        sm: 'h-9 px-4 text-sm',
        md: 'h-11 px-5 text-[15px]',
        lg: 'h-14 px-7 text-base',
      },
    },
    defaultVariants: { variant: 'primary', size: 'md' },
  }
)

export interface ButtonProps
  extends Omit<React.ButtonHTMLAttributes<HTMLButtonElement>,
    'onAnimationStart' | 'onDragStart' | 'onDragEnd' | 'onDrag'>,
    VariantProps<typeof buttonVariants> {
  /** Ajoute un reflet lumineux qui traverse le bouton (style 21st.dev). */
  shine?: boolean
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, shine, children, ...props }, ref) => (
    <motion.button
      ref={ref}
      whileHover={{ y: -1 }}
      whileTap={{ scale: 0.97 }}
      transition={{ type: 'spring', stiffness: 400, damping: 18 }}
      className={cn(buttonVariants({ variant, size }), 'overflow-hidden', className)}
      {...props}
    >
      {shine && (
        <span className="pointer-events-none absolute inset-0 -z-0 overflow-hidden rounded-full">
          <span className="absolute inset-y-0 -left-1/3 w-1/3 skew-x-[-20deg] bg-white/25 blur-md animate-shine" />
        </span>
      )}
      <span className="relative z-10 inline-flex items-center gap-2">{children}</span>
    </motion.button>
  )
)
Button.displayName = 'Button'
