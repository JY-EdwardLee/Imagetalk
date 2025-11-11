import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export default defineConfig({
   plugins: [react(), tailwindcss()],
   server: {
      host: true,
      port: 5173,
      allowedHosts: ['image-talk'],
      open: false,
      https: {
         key: fs.readFileSync(path.resolve(__dirname, 'cert/localhost-key.pem')),
         cert: fs.readFileSync(path.resolve(__dirname, 'cert/localhost.pem')),
      },
   },
});
