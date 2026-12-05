import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig(() => {
  return {
    plugins: [react(), tailwindcss()],
    build: {
      outDir: 'dist',
      rollupOptions: {
        output: {
          manualChunks(id) {
            if (id.includes('recharts') || id.includes('d3-')) return 'charts';
            if (id.includes('tesseract')) return 'ocr';
            if (id.includes('framer-motion') || id.includes('/motion-')) return 'motion';
            if (id.includes('axios')) return 'api';
            if (id.includes('i18next')) return 'localization';
          },
        },
      },
    },
  };
});
