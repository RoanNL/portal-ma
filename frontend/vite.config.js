import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

const BACKEND = 'http://127.0.0.1:8000';
const ROTAS_API = [
  '/saude',
  '/auth',
  '/entrar',
  '/sair',
  '/trocar-senha',
  '/sessao.json',
  '/privado',
  '/acessos',
  '/banco',
  '/decisao',
  '/esteira',
  '/api',
];

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: Object.fromEntries(
      ROTAS_API.map((rota) => [rota, { target: BACKEND, changeOrigin: false }])
    ),
  },
});