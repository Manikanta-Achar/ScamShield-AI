import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { productionApiRoot } from './src/utils/apiConfig.js';

export default defineConfig(({ command, mode }) => {
  if (command === 'build') productionApiRoot(loadEnv(mode, process.cwd(), 'VITE_').VITE_API_URL);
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
