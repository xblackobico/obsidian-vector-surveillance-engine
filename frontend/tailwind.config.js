export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        obsidian: {
          bg: '#05070d',
          panel: '#0d1118',
          panel2: '#121722',
          border: '#1f2937',
          accent: '#22d3ee',
          blue: '#2563eb',
          text: '#f9fafb',
          muted: '#94a3b8'
        }
      },
      boxShadow: {
        terminal: '0 8px 24px rgba(0,0,0,0.32)'
      }
    }
  },
  plugins: []
}
