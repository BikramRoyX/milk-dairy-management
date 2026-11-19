import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  build: {
    rolldownOptions: {
      output: {
        codeSplitting: {
          groups: [
            {
              name: 'charts',
              test: /[\\/]node_modules[\\/](?:chart\.js|react-chartjs-2|@kurkle)[\\/]/,
              priority: 20,
            },
            {
              name: 'qr-scanner',
              test: /[\\/]node_modules[\\/]html5-qrcode[\\/]/,
              priority: 20,
            },
          ],
        },
      },
    },
  },
});
