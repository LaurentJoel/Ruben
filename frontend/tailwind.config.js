/** @type {import('tailwindcss').Config} */
export default {
  // Preflight OFF : Tailwind est purement additif et ne réinitialise pas
  // le CSS hand-written existant (tokens.css / global.css continuent de régner).
  corePlugins: { preflight: false },
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        pine: { 900: '#0B2C25', 800: '#0E3B31', 700: '#14493C' },
        green: { 500: '#2FA37C', 400: '#43BE93' },
        amber: { 500: '#F0B24A', 600: '#E09A2E' },
        paper: { DEFAULT: '#F4EFE6', raised: '#FBF7EF', sunken: '#ECE4D6' },
        ink: { DEFAULT: '#17251F', soft: '#4A5A52', faint: '#7E8B83' },
        line: { DEFAULT: '#DED4C4', strong: '#C9BCA8' },
        sev: {
          critique: '#C4443B', eleve: '#E08A2E', modere: '#C9A227', faible: '#2FA37C',
        },
      },
      fontFamily: {
        display: ['Bricolage Grotesque', 'system-ui', 'sans-serif'],
        body: ['Figtree', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      borderRadius: { xl: '14px', '2xl': '22px' },
      boxShadow: {
        soft: '0 1px 2px rgba(14,59,49,.06), 0 2px 8px rgba(14,59,49,.05)',
        card: '0 4px 14px rgba(14,59,49,.10)',
        lift: '0 18px 48px rgba(11,44,37,.18)',
      },
      keyframes: {
        aurora: {
          '0%, 100%': { transform: 'translate(-10%, -10%) rotate(0deg)' },
          '50%': { transform: 'translate(10%, 10%) rotate(180deg)' },
        },
        shine: {
          '0%': { transform: 'translateX(-120%)' },
          '60%, 100%': { transform: 'translateX(120%)' },
        },
      },
      animation: {
        aurora: 'aurora 18s ease-in-out infinite',
        shine: 'shine 2.8s ease-in-out infinite',
      },
    },
  },
  plugins: [require('tailwindcss-animate')],
}
