/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        canvas: '#04120D',
        surface: {
          DEFAULT: '#071611',
          card: '#071A13',
          low: '#0F1E19',
          container: '#13231D',
          high: '#1E2D27',
          bright: '#2D3C36',
        },
        emerald: {
          glow: '#34D399',
          primary: '#10B981',
          mint: '#4EDEA3',
          sage: '#86EFAC',
        },
      },
      fontFamily: {
        display: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      boxShadow: {
        'emerald-glow': '0 0 24px rgba(16, 185, 129, 0.25)',
        'amber-glow': '0 0 24px rgba(245, 158, 11, 0.22)',
      },
    },
  },
  plugins: [],
};
