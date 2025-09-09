// src/pages/LoginPage.tsx
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useTheme } from '../contexts/ThemeContext'; // Importar useTheme
import { Button } from '../components/ui/button'; // Importar Button do Shadcn UI

// Componente para alternar o tema, pode ser reutilizado ou tornado um componente compartilhado
const ThemeToggle: React.FC = () => {
  const { theme, setTheme } = useTheme();

  const toggleTheme = () => {
    setTheme(theme === 'light' ? 'dark' : 'light');
  };

  return (
    <Button onClick={toggleTheme} className="flex-shrink-0">
      {theme === 'light' ? '🌙 Modo Escuro' : '☀️ Modo Claro'}
    </Button>
  );
};

function LoginPage(): JSX.Element {
  const [username, setUsername] = useState<string>('');
  const [password, setPassword] = useState<string>('');
  const navigate = useNavigate();

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();

    // --- SIMULAÇÃO DE AUTENTICAÇÃO NO FRONTEND ---
    // ATENÇÃO: ESTE MÉTODO É APENAS PARA DESENVOLVIMENTO NO FRONTEND!
    // NÃO É SEGURO PARA PRODUÇÃO.
    // Em um cenário real, você faria uma requisição ao backend aqui.

    if (username === 'recepcao' && password === 'Rec@$123') {
      console.log('Login bem-sucedido (simulado)!');
      localStorage.setItem('isLoggedIn', 'true'); 
      navigate('/'); // Redireciona para a raiz, que é protegida e leva ao MainApplicationLayout
    } else {
      alert('Credenciais inválidas (simuladas).');
      console.log('Login falhou (simulado).');
    }
  };

  return (
    // Container principal com classes Tailwind para tema, centralização e padding
    <div className="min-h-screen flex flex-col items-center justify-center bg-gray-100 dark:bg-gray-900 text-gray-900 dark:text-gray-100 p-4">
      {/* Container do formulário de login */}
      <div className="bg-white dark:bg-gray-800 shadow-xl rounded-lg p-8 md:p-10 w-full max-w-md">
        {/* Cabeçalho com título e botão de tema */}
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-3xl font-bold">Login</h2>
          <ThemeToggle /> {/* Adiciona o botão de alternar tema */}
        </div>
        
        {/* Formulário de login */}
        <form onSubmit={handleSubmit} className="space-y-6">
          <div>
            <label htmlFor="username" className="block text-sm font-medium">Usuário</label>
            <input
              type="text"
              id="username"
              value={username}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setUsername(e.target.value)}
              required
              // Classes Tailwind para inputs: background, borda, texto adaptativo ao tema, foco e espaçamento
              className="mt-1 block w-full px-4 py-2 border border-gray-300 dark:border-gray-700 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm
                         bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 placeholder-gray-400 dark:placeholder-gray-500"
            />
          </div>
          
          <div>
            <label htmlFor="password" className="block text-sm font-medium">Senha</label>
            <input
              type="password"
              id="password"
              value={password}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setPassword(e.target.value)}
              required
              // Mesmas classes para o campo de senha
              className="mt-1 block w-full px-4 py-2 border border-gray-300 dark:border-gray-700 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm
                         bg-white dark:bg-gray-700 text-gray-900 dark:text-gray-100 placeholder-gray-400 dark:placeholder-gray-500"
            />
          </div>
          
          {/* Botão de Entrar */}
          <Button 
            type="submit" 
            // Classes Tailwind para o botão: cor de fundo, texto, arredondamento, sombra e foco
            className="w-full py-2 bg-blue-600 hover:bg-blue-700 text-white font-semibold rounded-md shadow-md focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            Entrar
          </Button>
        </form>
      </div>
    </div>
  );
}

export default LoginPage;