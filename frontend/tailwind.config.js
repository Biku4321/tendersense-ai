/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        display: ['Syne', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        brand: {
          blue:   '#3b82f6',
          cyan:   '#06b6d4',
          purple: '#8b5cf6',
          green:  '#10b981',
        },
      },
      animation: {
        'gradient-flow': 'gradient-flow 5s ease infinite',
        'blob-morph':    'blob-morph 12s ease-in-out infinite',
        'float':         'float 5s ease-in-out infinite',
      },
      backgroundImage: {
        'blue-glow':   'radial-gradient(circle, rgba(59,130,246,0.15), transparent 70%)',
        'purple-glow': 'radial-gradient(circle, rgba(139,92,246,0.12), transparent 70%)',
      },
    },
  },
  plugins: [],
}
