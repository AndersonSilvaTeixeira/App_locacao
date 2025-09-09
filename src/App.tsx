// src/App.tsx

import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';

// Importa o ThemeProvider
import { ThemeProvider } from './contexts/ThemeContext';

// Imports para autenticação e layout
import LoginPage from './pages/LoginPage';
import ProtectedRoute from './components/ProtectedRoute';
import MainApplicationLayout from './components/MainApplicationLayout';

// Este componente conterá as definições de rota
function AppRoutes(): JSX.Element {
  return (
    <Routes>
      {/* Rota pública: Tela de Login */}
      {/* LoginPage agora tem acesso ao ThemeProvider porque é um descendente direto */}
      <Route path="/login" element={<LoginPage />} />

      {/* 
        Rotas protegidas: 
        MainApplicationLayout não precisa ser envolvido pelo ThemeProvider aqui,
        já que AppRoutes já está dentro de ThemeProvider.
      */}
      <Route element={<ProtectedRoute />}>
        <Route 
          path="/*" // Captura todas as outras rotas para serem protegidas
          element={<MainApplicationLayout />} 
        />
      </Route>

      {/* Rota padrão: redireciona para o login se nenhuma rota for correspondida */}
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}

// O componente de nível superior que encapsula todo o aplicativo
function App(): JSX.Element {
  return (
    <Router>
      <ThemeProvider> {/* O ThemeProvider agora envolve todo o conteúdo do roteador */}
        <AppRoutes /> {/* O componente com as rotas é renderizado aqui */}
      </ThemeProvider>
    </Router>
  );
}

export default App;