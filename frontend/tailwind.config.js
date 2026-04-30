/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          400: '#60a5fa',
          500: '#3b82f6',
          600: '#2563eb',
        },
        surface: {
          900: '#050b1a',
          800: '#0d1526',
          700: '#131e35',
          600: '#1a2848',
        },
      },
      backdropBlur: { xs: '2px' },
      boxShadow: {
        glass:    '0 4px 32px rgba(0,0,0,0.4), inset 0 1px 0 rgba(255,255,255,0.06)',
        glow:     '0 0 24px rgba(59,130,246,0.4)',
        'glow-sm':'0 0 12px rgba(59,130,246,0.25)',
      },
    },
  },
  plugins: [],
}
