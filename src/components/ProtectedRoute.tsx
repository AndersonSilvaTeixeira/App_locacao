// src/components/ProtectedRoute.tsx
import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';

function ProtectedRoute(): JSX.Element { // Adicionado o tipo de retorno JSX.Element
  const isAuthenticated: string | null = localStorage.getItem('isLoggedIn');

  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />;
}

export default ProtectedRoute;