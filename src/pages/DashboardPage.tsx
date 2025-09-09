// src/pages/DashboardPage.tsx
import React from 'react';
import { useNavigate } from 'react-router-dom';

function DashboardPage(): JSX.Element { // Adicionado o tipo de retorno JSX.Element
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('isLoggedIn');
    navigate('/login'); 
  };

  return (
    <div style={{ 
      display: 'flex', 
      flexDirection: 'column', 
      alignItems: 'center', 
      justifyContent: 'center', 
      minHeight: '100vh', 
      backgroundColor: '#e0f7fa',
      textAlign: 'center'
    }}>
      <div style={{ 
        backgroundColor: '#fff', 
        padding: '40px', 
        borderRadius: '8px', 
        boxShadow: '0 4px 8px rgba(0, 0, 0, 0.1)',
        maxWidth: '600px',
        width: '100%'
      }}>
        <h2 style={{ color: '#007bff', marginBottom: '20px' }}>Bem-vindo ao seu Dashboard!</h2>
        <p style={{ fontSize: '18px', color: '#555', marginBottom: '30px' }}>
          Você está logado e pode acessar o conteúdo protegido da aplicação.
        </p>
        <button 
          onClick={handleLogout} 
          style={{ 
            padding: '12px 20px', 
            backgroundColor: '#dc3545', 
            color: 'white', 
            border: 'none', 
            borderRadius: '4px', 
            fontSize: '18px', 
            cursor: 'pointer',
            transition: 'background-color 0.3s ease'
          }}
          onMouseOver={(e) => (e.currentTarget.style.backgroundColor = '#c82333')}
          onMouseOut={(e) => (e.currentTarget.style.backgroundColor = '#dc3545')}
        >
          Sair
        </button>
      </div>
    </div>
  );
}

export default DashboardPage;