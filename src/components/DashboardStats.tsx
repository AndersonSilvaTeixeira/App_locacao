// src/components/DashboardStats.tsx

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';

interface DashboardStatsData {
  totalRentals: number;
  activeRentals: number;
  totalEquipments: number;
  availableEquipments: number;
  totalPeople: number;
}

const DashboardStats: React.FC = () => {
  const [stats, setStats] = useState<DashboardStatsData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        setLoading(true);
        const response = await axios.get<DashboardStatsData>('http://192.168.0.75:5000/api/dashboard-stats');
        setStats(response.data);
      } catch (err) {
        if (axios.isAxiosError(err)) {
          setError(`Erro ao carregar dados do dashboard: ${err.message}`);
        } else {
          setError('Ocorreu um erro desconhecido ao carregar dados do dashboard.');
        }
        console.error('Erro ao carregar dados do dashboard:', err);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
  }, []);

  if (loading) {
    return <div className="p-4 text-gray-700 dark:text-gray-300">Carregando dados do dashboard...</div>;
  }

  if (error) {
    return <div className="text-red-500 p-4">{error}</div>;
  }

  if (!stats) {
    return <div className="p-4 text-gray-700 dark:text-gray-300">Nenhum dado de dashboard disponível.</div>;
  }

  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 p-4">
      {/* ATUALIZAÇÃO: Adiciona classes dark: para os Cards */}
      <Card className="dark:bg-gray-700 dark:border-gray-600 dark:text-gray-100 dark:shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Total de Locações</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.totalRentals}</div>
          <p className="text-xs text-muted-foreground dark:text-gray-400">Locações registradas</p>
        </CardContent>
      </Card>
      <Card className="dark:bg-gray-700 dark:border-gray-600 dark:text-gray-100 dark:shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Locações Ativas</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.activeRentals}</div>
          <p className="text-xs text-muted-foreground dark:text-gray-400">Equipamentos atualmente alugados</p>
        </CardContent>
      </Card>
      <Card className="dark:bg-gray-700 dark:border-gray-600 dark:text-gray-100 dark:shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Total de Equipamentos</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.totalEquipments}</div>
          <p className="text-xs text-muted-foreground dark:text-gray-400">Equipamentos registrados</p>
        </CardContent>
      </Card>
      <Card className="dark:bg-gray-700 dark:border-gray-600 dark:text-gray-100 dark:shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Equipamentos Disponíveis</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.availableEquipments}</div>
          <p className="text-xs text-muted-foreground dark:text-gray-400">Prontos para locação</p>
        </CardContent>
      </Card>
      <Card className="dark:bg-gray-700 dark:border-gray-600 dark:text-gray-100 dark:shadow-lg">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <CardTitle className="text-sm font-medium">Total de Pessoas</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="text-2xl font-bold">{stats.totalPeople}</div>
          <p className="text-xs text-muted-foreground dark:text-gray-400">Pessoas registradas</p>
        </CardContent>
      </Card>
    </div>
  );
};

export default DashboardStats;