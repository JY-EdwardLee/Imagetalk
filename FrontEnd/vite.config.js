import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import fs from 'fs';
import path from 'path';
import { env } from 'node:process';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

export default defineConfig(({ command }) => {
   const isServe = command === 'serve';
   let httpsOptions;

   if (isServe) {
      const keyPath = path.resolve(__dirname, 'cert/localhost-key.pem');
      const certPath = path.resolve(__dirname, 'cert/localhost.pem');

      if (env.VITE_DEV_HTTPS !== 'false' && fs.existsSync(keyPath) && fs.existsSync(certPath)) {
         httpsOptions = {
            key: fs.readFileSync(keyPath),
            cert: fs.readFileSync(certPath),
         };
      }
   }

   const reactPlugin = isServe
      ? react()
      : react({
           babel: {
              plugins: ['transform-remove-console'],
           },
        });

   return {
      plugins: [reactPlugin, tailwindcss()],
      server: isServe
         ? {
              host: true,
              port: 5173,
              allowedHosts: ['image-talk'],
              open: false,
              https: httpsOptions,
           }
         : undefined,
   };
});
