// src/contexts/ThemeContext.tsx

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

// Define os tipos de tema possíveis
type Theme = 'light' | 'dark';

// Define a interface para o valor do contexto
interface ThemeContextType {
  theme: Theme;
  setTheme: (theme: Theme) => void;
}

// Cria o contexto com um valor inicial indefinido
const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

// Props para o ThemeProvider
interface ThemeProviderProps {
  children: ReactNode;
}

// Componente Provedor de Tema
export const ThemeProvider: React.FC<ThemeProviderProps> = ({ children }) => {
  // Tenta carregar o tema do localStorage, ou define 'light' como padrão
  const initialTheme = (localStorage.getItem('theme') as Theme) || 'light';
  const [theme, setThemeState] = useState<Theme>(initialTheme);

  // Efeito colateral para aplicar a classe 'dark' ao <html> e salvar no localStorage
  useEffect(() => {
    const root = window.document.documentElement; // Refere-se ao elemento <html>
    
    // Remove as classes 'light' e 'dark' existentes para evitar conflitos
    root.classList.remove('light', 'dark');
    // Adiciona a classe do tema atual
    root.classList.add(theme);

    // Salva a preferência do usuário no localStorage
    localStorage.setItem('theme', theme);
  }, [theme]); // Roda sempre que o tema muda

  // Função para atualizar o tema
  const setTheme = (newTheme: Theme) => {
    setThemeState(newTheme);
  };

  return (
    <ThemeContext.Provider value={{ theme, setTheme }}>
      {children}
    </ThemeContext.Provider>
  );
};

// Hook personalizado para consumir o contexto de tema
export const useTheme = () => {
  const context = useContext(ThemeContext);
  if (context === undefined) {
    throw new Error('useTheme must be used within a ThemeProvider');
  }
  return context;
};
