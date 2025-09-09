// src/components/EquipmentManager.tsx

import React, { useState, useEffect } from 'react';
import axios from 'axios';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from './ui/table';
import { Input } from './ui/input';
import { Button } from './ui/button';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
  DialogTrigger,
} from './ui/dialog';
import { Label } from './ui/label';
import { // <-- NOVAS IMPORTAÇÕES AQUI
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';

interface Equipment {
  id: string;
  name: string;
  serialNumber: number | null;
  status: string; // O tipo continua string para aceitar "Disponível" ou "Indisponível"
}

const EquipmentManager: React.FC = () => {
  const [equipment, setEquipment] = useState<Equipment[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Estados para o formulário de Adicionar Equipamento
  const [isAddDialogOpen, setIsAddDialogOpen] = useState<boolean>(false);
  const [newEqName, setNewEqName] = useState<string>('');
  const [newEqSerial, setNewEqSerial] = useState<string>(''); // Serial pode ser string ao inserir
  const [newEqStatus, setNewEqStatus] = useState<string>(''); // Agora será selecionado de um dropdown
  const [addingEquipment, setAddingEquipment] = useState<boolean>(false);

  // Estados para o formulário de Editar Equipamento
  const [isEditDialogOpen, setIsEditDialogOpen] = useState<boolean>(false);
  const [currentEquipment, setCurrentEquipment] = useState<Equipment | null>(null);
  const [editingEquipment, setEditingEquipment] = useState<boolean>(false);

  const fetchEquipment = async () => {
    try {
      setLoading(true);
      const response = await axios.get<Equipment[]>('http://192.168.0.75:5000/api/equipments');
      setEquipment(response.data);
      setError(null);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(`Erro ao carregar equipamentos: ${err.message}`);
      } else {
        setError('Ocorreu um erro desconhecido ao carregar equipamentos.');
      }
      console.error('Erro ao carregar equipamentos:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchEquipment();
  }, []);

  const filteredEquipment = equipment.filter((eq) => {
    const eqName = eq?.name ?? '';
    const serial = eq?.serialNumber ? String(eq.serialNumber) : '';
    const status = eq?.status ?? '';
    const lowerCaseSearchTerm = searchTerm.toLowerCase();

    return (
      eqName.toLowerCase().includes(lowerCaseSearchTerm) ||
      serial.toLowerCase().includes(lowerCaseSearchTerm) ||
      status.toLowerCase().includes(lowerCaseSearchTerm)
    );
  });

  const handleAddEquipment = async () => {
    if (!newEqName || !newEqSerial || !newEqStatus) {
      setError('Por favor, preencha todos os campos.');
      return;
    }
    setAddingEquipment(true);
    try {
      await axios.post('http://192.168.0.75:5000/api/equipments', {
        name: newEqName,
        serialNumber: newEqSerial, // Envia como string, o backend converte
        status: newEqStatus,
      });
      setIsAddDialogOpen(false);
      setNewEqName('');
      setNewEqSerial('');
      setNewEqStatus('');
      setError(null);
      fetchEquipment();
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(`Erro ao adicionar equipamento: ${err.message}`);
      } else {
        setError('Ocorreu um erro desconhecido ao adicionar equipamento.');
      }
      console.error('Erro ao adicionar equipamento:', err);
    } finally {
      setAddingEquipment(false);
    }
  };

  const handleEditClick = (eq: Equipment) => {
    setCurrentEquipment(eq);
    setIsEditDialogOpen(true);
  };

  const handleUpdateEquipment = async () => {
    if (!currentEquipment || !currentEquipment.name || !currentEquipment.status) {
      setError('Por favor, preencha os campos obrigatórios para atualizar.');
      return;
    }
    setEditingEquipment(true);
    try {
      // Serial Number pode vir como null do backend ou ser digitado como string
      const serialToSend = currentEquipment.serialNumber !== null ? String(currentEquipment.serialNumber) : null;
      await axios.put(`http://192.168.0.75:5000/api/equipments/${currentEquipment.id}`, {
        ...currentEquipment,
        serialNumber: serialToSend // Garante que serialNumber seja string ou null
      });
      setIsEditDialogOpen(false);
      setCurrentEquipment(null);
      setError(null);
      fetchEquipment();
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(`Erro ao atualizar equipamento: ${err.message}`);
      } else {
        setError('Ocorreu um erro desconhecido ao atualizar equipamento.');
      }
      console.error('Erro ao atualizar equipamento:', err);
    } finally {
      setEditingEquipment(false);
    }
  };

  const handleDeleteEquipment = async (id: string) => {
    if (window.confirm('Tem certeza que deseja excluir este equipamento?')) {
      try {
        await axios.delete(`http://192.168.0.75:5000/api/equipments/${id}`);
        setError(null);
        fetchEquipment();
      } catch (err) {
        if (axios.isAxiosError(err)) {
          setError(`Erro ao excluir equipamento: ${err.message}`);
        } else {
          setError('Ocorreu um erro desconhecido ao excluir equipamento.');
        }
        console.error('Erro ao excluir equipamento:', err);
      }
    }
  };

  if (loading) {
    return <div className="p-4 text-gray-700 dark:text-gray-300">Carregando equipamentos...</div>;
  }

  return (
    <div className="space-y-4 p-4">
      <h2 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Gerenciamento de Equipamentos</h2>
      {error && <div className="text-red-500 bg-red-100 dark:bg-red-900/20 dark:text-red-300 p-2 rounded">{error}</div>}
      <Input
        placeholder="Buscar equipamentos por nome, serial ou status..."
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        className="max-w-lg dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
      />
      <div className="rounded-md border dark:border-gray-700">
        <Table>
          <TableHeader>
            <TableRow className="dark:bg-gray-700 dark:hover:bg-gray-600">
              <TableHead className="w-[100px] text-gray-700 dark:text-gray-300">ID</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Nome</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Número de Série</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Status</TableHead>
              <TableHead className="text-right text-gray-700 dark:text-gray-300">Ações</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredEquipment.length > 0 ? (
              filteredEquipment.map((eq) => (
                <TableRow key={eq.id} className="dark:hover:bg-gray-700 dark:border-gray-700">
                  <TableCell className="font-medium text-gray-700 dark:text-gray-200">{eq.id}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{eq.name}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{eq.serialNumber ?? 'N/A'}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{eq.status}</TableCell>
                  <TableCell className="text-right">
                    <Button
                      variant="outline"
                      size="sm"
                      className="mr-2 dark:bg-gray-600 dark:text-gray-50 dark:border-gray-500 dark:hover:bg-gray-500"
                      onClick={() => handleEditClick(eq)}
                    >
                      Editar
                    </Button>
                    <Button
                      variant="destructive"
                      size="sm"
                      className="dark:bg-red-700 dark:text-red-50 dark:hover:bg-red-600"
                      onClick={() => handleDeleteEquipment(eq.id)}
                    >
                      Excluir
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            ) : (
              <TableRow className="dark:hover:bg-gray-700 dark:border-gray-700">
                <TableCell colSpan={5} className="h-24 text-center text-gray-700 dark:text-gray-300">
                  Nenhum equipamento encontrado.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {/* Diálogo para Adicionar Equipamento */}
      <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
        <DialogTrigger asChild>
          <Button className="dark:bg-blue-600 dark:text-white dark:hover:bg-blue-700">Adicionar Novo Equipamento</Button>
        </DialogTrigger>
        <DialogContent className="sm:max-w-[425px] dark:bg-gray-800 dark:text-gray-50 dark:border-gray-700">
          <DialogHeader>
            <DialogTitle className="dark:text-gray-50">Adicionar Novo Equipamento</DialogTitle>
            <DialogDescription className="dark:text-gray-300">
              Preencha os dados do novo equipamento.
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-4 py-4">
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="newEqName" className="text-right dark:text-gray-200">
                Nome
              </Label>
              <Input
                id="newEqName"
                value={newEqName}
                onChange={(e) => setNewEqName(e.target.value)}
                className="col-span-3 dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="newEqSerial" className="text-right dark:text-gray-200">
                Nº de Série
              </Label>
              <Input
                id="newEqSerial"
                value={newEqSerial}
                onChange={(e) => setNewEqSerial(e.target.value)}
                className="col-span-3 dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <Label htmlFor="newEqStatus" className="text-right dark:text-gray-200">
                Status
              </Label>
              {/* SELECT PARA ADICIONAR EQUIPAMENTO */}
              <Select
                onValueChange={setNewEqStatus}
                value={newEqStatus}
              >
                <SelectTrigger id="newEqStatus" className="col-span-3 dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  <SelectValue placeholder="Selecione o status" />
                </SelectTrigger>
                <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  <SelectItem value="Disponível">Disponível</SelectItem>
                  <SelectItem value="Indisponível">Indisponível</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>
          <DialogFooter>
            <Button type="submit" onClick={handleAddEquipment} disabled={addingEquipment} className="dark:bg-blue-600 dark:text-white dark:hover:bg-blue-700">
              {addingEquipment ? 'Adicionando...' : 'Adicionar Equipamento'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Diálogo para Editar Equipamento */}
      {currentEquipment && (
        <Dialog open={isEditDialogOpen} onOpenChange={setIsEditDialogOpen}>
          <DialogContent className="sm:max-w-[425px] dark:bg-gray-800 dark:text-gray-50 dark:border-gray-700">
            <DialogHeader>
              <DialogTitle className="dark:text-gray-50">Editar Equipamento</DialogTitle>
              <DialogDescription className="dark:text-gray-300">
                Altere os dados do equipamento e clique em salvar.
              </DialogDescription>
            </DialogHeader>
            <div className="grid gap-4 py-4">
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="editEqName" className="text-right dark:text-gray-200">
                  Nome
                </Label>
                <Input
                  id="editEqName"
                  value={currentEquipment.name}
                  onChange={(e) => setCurrentEquipment({ ...currentEquipment, name: e.target.value })}
                  className="col-span-3 dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="editEqSerial" className="text-right dark:text-gray-200">
                  Nº de Série
                </Label>
                <Input
                  id="editEqSerial"
                  value={currentEquipment.serialNumber ?? ''} // Exibe vazio se null
                  onChange={(e) => setCurrentEquipment({ ...currentEquipment, serialNumber: e.target.value === '' ? null : Number(e.target.value) })}
                  className="col-span-3 dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
                />
              </div>
              <div className="grid grid-cols-4 items-center gap-4">
                <Label htmlFor="editEqStatus" className="text-right dark:text-gray-200">
                  Status
                </Label>
                {/* SELECT PARA EDITAR EQUIPAMENTO */}
                <Select
                  onValueChange={(value) => setCurrentEquipment({ ...currentEquipment, status: value })}
                  value={currentEquipment.status}
                >
                  <SelectTrigger id="editEqStatus" className="col-span-3 dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    <SelectValue placeholder="Selecione o status" />
                  </SelectTrigger>
                  <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    <SelectItem value="Disponível">Disponível</SelectItem>
                    <SelectItem value="Indisponível">Indisponível</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <DialogFooter>
              <Button type="submit" onClick={handleUpdateEquipment} disabled={editingEquipment} className="dark:bg-blue-600 dark:text-white dark:hover:bg-blue-700">
                {editingEquipment ? 'Salvando...' : 'Salvar Alterações'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};

export default EquipmentManager;