// C:/App_locacao/vite.config.js

import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path'; // Importa o módulo 'path' do Node.js

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      // Define o alias '@' para apontar para o diretório 'src'
      // '__dirname' é uma variável global do Node.js que representa o diretório do arquivo atual.
      // path.resolve() garante que o caminho seja absoluto e funcione em diferentes sistemas operacionais.
      '@': path.resolve(__dirname, './src'),
    },
  },
  // Você pode adicionar de volta o 'server.host: true' se precisar acessar de outras máquinas
  // server: {
  //   host: true,
  // },
});