/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#05070D',
        surface: { 0: '#080B14', 1: '#0C111C', 2: '#121826', 3: '#1A2233' },
        line: { DEFAULT: '#1E2738', strong: '#2D3A52' },
        ink: { DEFAULT: '#EEF2FA', soft: '#B3BDD0', mute: '#8491A8' },
        accent: { DEFAULT: '#4F8DFF', soft: '#12254A', strong: '#8DB8FF' },
        emerald: { DEFAULT: '#2FD8A0', soft: '#0D3329', strong: '#7BEBC6' },
        warn: { DEFAULT: '#F5B94A', soft: '#3A2C10' },
        danger: { DEFAULT: '#F4727F', soft: '#3A1820' },
        violet: { DEFAULT: '#9B8CFF', soft: '#241F4A' },
      },
      fontFamily: {
        sans: ['"Inter Variable"', 'system-ui', 'sans-serif'],
        display: ['"Space Grotesk Variable"', '"Inter Variable"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono Variable"', 'ui-monospace', 'monospace'],
      },
      borderRadius: { '2xl': '1.25rem', '3xl': '1.5rem' },
      boxShadow: {
        panel: '0 1px 0 rgba(255,255,255,0.05) inset, 0 20px 50px -24px rgba(0,0,0,0.85)',
        lift: '0 1px 0 rgba(255,255,255,0.08) inset, 0 28px 60px -22px rgba(0,0,0,0.9), 0 0 0 1px rgba(79,141,255,0.15)',
        glow: '0 0 40px -6px rgba(79,141,255,0.55)',
        'glow-green': '0 0 40px -6px rgba(47,216,160,0.5)',
      },
      backgroundImage: {
        'grad-accent': 'linear-gradient(135deg,#4F8DFF 0%,#2FD8A0 100%)',
        'grad-panel': 'linear-gradient(180deg,rgba(255,255,255,0.045) 0%,rgba(255,255,255,0.012) 100%)',
      },
      keyframes: {
        shimmer: { '0%': { backgroundPosition: '-200% 0' }, '100%': { backgroundPosition: '200% 0' } },
        floaty: { '0%,100%': { transform: 'translateY(0)' }, '50%': { transform: 'translateY(-6px)' } },
        pulseRing: { '0%': { transform: 'scale(0.9)', opacity: '0.7' }, '100%': { transform: 'scale(1.8)', opacity: '0' } },
        riseIn: { '0%': { opacity: '0', transform: 'translateY(10px)' }, '100%': { opacity: '1', transform: 'none' } },
      },
      animation: {
        shimmer: 'shimmer 2s linear infinite',
        floaty: 'floaty 6s ease-in-out infinite',
        pulseRing: 'pulseRing 2s ease-out infinite',
        riseIn: 'riseIn .4s ease-out both',
      },
    },
  },
  plugins: [],
}
