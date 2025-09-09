// src/components/MainApplicationLayout.tsx

import React from 'react';
import { Routes, Route, Link, useLocation, useNavigate } from 'react-router-dom'; // IMPORTAR useNavigate AQUI!

// Importa os componentes de UI
import { Tabs, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Button } from '../components/ui/button';

// Importa os componentes de gerenciamento
import DashboardStats from '../components/DashboardStats';
import PersonManager from '../components/PersonManager';
import EquipmentManager from '../components/EquipmentManager';
import RentalManager from '../components/RentalManager';

// Importa o hook useTheme do ThemeContext (ThemeContext estará disponível por um Provider pai)
import { useTheme } from '../contexts/ThemeContext';

// Componente para alternar o tema
const ThemeToggle: React.FC = () => {
  const { theme, setTheme } = useTheme();

  const toggleTheme = () => {
    setTheme(theme === 'light' ? 'dark' : 'light');
  };

  return (
    <Button onClick={toggleTheme} className="ml-4 flex-shrink-0">
      {theme === 'light' ? '🌙 Modo Escuro' : '☀️ Modo Claro'}
    </Button>
  );
};

// Este componente representa o layout completo da aplicação após o login.
// Ele contém a barra de navegação, o ThemeToggle e as rotas internas protegidas.
function MainApplicationLayout(): JSX.Element {
  const location = useLocation();
  const navigate = useNavigate(); // Inicializar useNavigate

  // Função para deslogar
  const handleLogout = () => {
    localStorage.removeItem('isLoggedIn'); // Remove a flag de "logado" do localStorage
    navigate('/login'); // Redireciona para a tela de login
  };

  let activeTab = 'dashboard';
  if (location.pathname.startsWith('/people')) {
    activeTab = 'people';
  } else if (location.pathname.startsWith('/equipments')) {
    activeTab = 'equipments';
  } else if (location.pathname.startsWith('/rentals')) {
    activeTab = 'rentals';
  }

  return (
    <div className="min-h-screen bg-gray-100 dark:bg-gray-900 p-4 flex flex-col text-gray-800 dark:text-gray-200">
      <header className="bg-white dark:bg-gray-800 shadow p-4 rounded-lg mb-4 flex flex-col sm:flex-row justify-between items-center gap-4 flex-shrink-0">
        <h1 className="text-3xl font-bold text-gray-800 dark:text-gray-100 text-center sm:text-left">Sistema de Locação de Equipamentos</h1>
        <nav className="w-full sm:w-auto flex items-center">
          <Tabs value={activeTab} className="w-full">
            <TabsList className="grid w-full grid-cols-4">
              <TabsTrigger value="dashboard" asChild>
                <Link to="/">Dashboard</Link>
              </TabsTrigger>
              <TabsTrigger value="people" asChild>
                <Link to="/people">Pessoas</Link>
              </TabsTrigger>
              <TabsTrigger value="equipments" asChild>
                <Link to="/equipments">Equipamentos</Link>
              </TabsTrigger>
              <TabsTrigger value="rentals" asChild>
                <Link to="/rentals">Locações</Link>
              </TabsTrigger>
            </TabsList>
          </Tabs>
          <ThemeToggle />
          {/* Adicionar o botão de deslogar aqui */}
          <Button 
            onClick={handleLogout} 
            className="ml-4 flex-shrink-0 bg-red-500 hover:bg-red-600" // Adicione estilos para destacá-lo
          >
            Sair
          </Button>
        </nav>
      </header>
      <main className="bg-white dark:bg-gray-800 shadow p-4 rounded-lg flex-grow">
        <Routes>
          <Route path="/" element={<DashboardStats />} />
          <Route path="/people" element={<PersonManager />} />
          <Route path="/equipments" element={<EquipmentManager />} />
          <Route path="/rentals" element={<RentalManager />} />
          <Route path="*" element={<h2 className="text-xl text-red-500 text-center p-8">Página não encontrada!</h2>} />
        </Routes>
      </main>
    </div>
  );
}

export default MainApplicationLayout;