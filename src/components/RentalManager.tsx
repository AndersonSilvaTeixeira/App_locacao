// src/components/RentalManager.tsx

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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select'; // Componentes de Select para Person, Equipment e Status

interface Rental {
  id: string;
  personId: string;
  personName: string;
  equipmentId: string;
  equipmentName: string;
  equipmentSerial: number | null;
  rentDate: string; // Formato YYYY-MM-DD
  expectedReturnDate: string; // Formato YYYY-MM-DD
  actualReturnDate: string | null; // Formato YYYY-MM-DD ou null
  status: string;
  notes: string | null;
}

interface PersonOption {
  id: string;
  name: string;
  department: string;
}

interface EquipmentOption {
  id: string;
  name: string;
  serialNumber: number | null;
  status: string;
}

const RentalManager: React.FC = () => {
  const [rentals, setRentals] = useState<Rental[]>([]);
  const [peopleOptions, setPeopleOptions] = useState<PersonOption[]>([]);
  const [equipmentOptions, setEquipmentOptions] = useState<EquipmentOption[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>('');

  // Estados para o formulário de Adicionar Locação
  const [isAddDialogOpen, setIsAddDialogOpen] = useState<boolean>(false);
  const [newRentalPersonId, setNewRentalPersonId] = useState<string>('');
  const [newRentalEquipmentId, setNewRentalEquipmentId] = useState<string>('');
  const [newRentalRentDate, setNewRentalRentDate] = useState<string>('');
  const [newRentalExpectedReturnDate, setNewRentalExpectedReturnDate] = useState<string>('');
  const [newRentalActualReturnDate, setNewRentalActualReturnDate] = useState<string>('');
  const [newRentalStatus, setNewRentalStatus] = useState<string>('');
  const [newRentalNotes, setNewRentalNotes] = useState<string>('');
  const [addingRental, setAddingRental] = useState<boolean>(false);

  // Estados para o formulário de Editar Locação
  const [isEditDialogOpen, setIsEditDialogOpen] = useState<boolean>(false);
  const [currentRental, setCurrentRental] = useState<Rental | null>(null);
  const [editingRental, setEditingRental] = useState<boolean>(false);

  const fetchRentals = async () => {
    try {
      setLoading(true);
      const response = await axios.get<Rental[]>('http://192.168.0.75:5000/api/rentals');
      setRentals(response.data);
      setError(null);
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(`Erro ao carregar locações: ${err.message}`);
      } else {
        setError('Ocorreu um erro desconhecido ao carregar locações.');
      }
      console.error('Erro ao carregar locações:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchDependencies = async () => {
    try {
      const peopleRes = await axios.get<PersonOption[]>('http://192.168.0.75:5000/api/people');
      setPeopleOptions(peopleRes.data);
      const equipmentRes = await axios.get<EquipmentOption[]>('http://192.168.0.75:5000/api/equipments/available');
      setEquipmentOptions(equipmentRes.data);
    } catch (err) {
      console.error('Erro ao carregar opções de pessoas/equipamentos:', err);
      setError('Erro ao carregar opções de pessoas ou equipamentos.');
    }
  };

  useEffect(() => {
    fetchRentals();
    fetchDependencies();
  }, []);

  const filteredRentals = rentals.filter((rental) => {
    const personName = rental?.personName ?? '';
    const equipmentName = rental?.equipmentName ?? '';
    const status = rental?.status ?? '';
    const notes = rental?.notes ?? '';
    const rentDate = rental?.rentDate ?? '';
    const expectedReturnDate = rental?.expectedReturnDate ?? '';
    const actualReturnDate = rental?.actualReturnDate ?? '';

    const lowerCaseSearchTerm = searchTerm.toLowerCase();

    return (
      personName.toLowerCase().includes(lowerCaseSearchTerm) ||
      equipmentName.toLowerCase().includes(lowerCaseSearchTerm) ||
      status.toLowerCase().includes(lowerCaseSearchTerm) ||
      notes.toLowerCase().includes(lowerCaseSearchTerm) ||
      rentDate.toLowerCase().includes(lowerCaseSearchTerm) ||
      expectedReturnDate.toLowerCase().includes(lowerCaseSearchTerm) ||
      actualReturnDate.toLowerCase().includes(lowerCaseSearchTerm)
    );
  });

  const handleAddRental = async () => {
    if (!newRentalPersonId || !newRentalEquipmentId || !newRentalRentDate || !newRentalExpectedReturnDate || !newRentalStatus) {
      setError('Por favor, preencha todos os campos obrigatórios.');
      return;
    }
    setAddingRental(true);
    try {
      await axios.post('http://192.168.0.75:5000/api/rentals', {
        personId: newRentalPersonId,
        equipmentId: newRentalEquipmentId,
        rentDate: newRentalRentDate,
        expectedReturnDate: newRentalExpectedReturnDate,
        actualReturnDate: newRentalActualReturnDate || null,
        status: newRentalStatus,
        notes: newRentalNotes || null,
      });
      setIsAddDialogOpen(false);
      setNewRentalPersonId('');
      setNewRentalEquipmentId('');
      setNewRentalRentDate('');
      setNewRentalExpectedReturnDate('');
      setNewRentalActualReturnDate('');
      setNewRentalStatus('');
      setNewRentalNotes('');
      setError(null);
      fetchRentals();
      fetchDependencies();
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(`Erro ao adicionar locação: ${err.message}`);
      } else {
        setError('Ocorreu um erro desconhecido ao adicionar locação.');
      }
      console.error('Erro ao adicionar locação:', err);
    } finally {
      setAddingRental(false);
    }
  };

  const handleEditClick = (rental: Rental) => {
    setCurrentRental(rental);
    setIsEditDialogOpen(true);
  };

  const handleUpdateRental = async () => {
    if (!currentRental || !currentRental.personId || !currentRental.equipmentId || !currentRental.rentDate || !currentRental.expectedReturnDate || !currentRental.status) {
      setError('Por favor, preencha todos os campos obrigatórios para atualizar.');
      return;
    }
    setEditingRental(true);
    try {
      await axios.put(`http://192.168.0.75:5000/api/rentals/${currentRental.id}`, {
        ...currentRental,
        actualReturnDate: currentRental.actualReturnDate || null,
        notes: currentRental.notes || null,
      });
      setIsEditDialogOpen(false);
      setCurrentRental(null);
      setError(null);
      fetchRentals();
      fetchDependencies();
    } catch (err) {
      if (axios.isAxiosError(err)) {
        setError(`Erro ao atualizar locação: ${err.message}`);
      } else {
        setError('Ocorreu um erro desconhecido ao atualizar locação.');
      }
      console.error('Erro ao atualizar locação:', err);
    } finally {
      setEditingRental(false);
    }
  };

  const handleDeleteRental = async (id: string) => {
    if (window.confirm('Tem certeza que deseja excluir esta locação?')) {
      try {
        await axios.delete(`http://192.168.0.75:5000/api/rentals/${id}`);
        setError(null);
        fetchRentals();
        fetchDependencies();
      } catch (err) {
        if (axios.isAxiosError(err)) {
          setError(`Erro ao excluir locação: ${err.message}`);
        } else {
          setError('Ocorreu um erro desconhecido ao excluir locação.');
        }
        console.error('Erro ao excluir locação:', err);
      }
    }
  };

  if (loading) {
    return <div className="p-4 text-gray-700 dark:text-gray-300">Carregando locações...</div>;
  }

  return (
    <div className="space-y-4 p-4">
      <h2 className="text-2xl font-bold text-gray-800 dark:text-gray-100">Gerenciamento de Locações</h2>
      {error && <div className="text-red-500 bg-red-100 dark:bg-red-900/20 dark:text-red-300 p-2 rounded">{error}</div>}
      <Input
        placeholder="Buscar locações por pessoa, equipamento, status ou datas..."
        value={searchTerm}
        onChange={(e) => setSearchTerm(e.target.value)}
        className="max-w-lg dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
      />
      <div className="rounded-md border dark:border-gray-700">
        <Table>
          <TableHeader>
            <TableRow className="dark:bg-gray-700 dark:hover:bg-gray-600">
              <TableHead className="w-[100px] text-gray-700 dark:text-gray-300">ID</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Pessoa</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Equipamento</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Data Locação</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Devolução Prevista</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Devolução Real</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Status</TableHead>
              <TableHead className="text-gray-700 dark:text-gray-300">Notas</TableHead>
              <TableHead className="text-right text-gray-700 dark:text-gray-300">Ações</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredRentals.length > 0 ? (
              filteredRentals.map((rental) => (
                <TableRow key={rental.id} className="dark:hover:bg-gray-700 dark:border-gray-700">
                  <TableCell className="font-medium text-gray-700 dark:text-gray-200">{rental.id}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.personName}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.equipmentName}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.rentDate}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.expectedReturnDate}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.actualReturnDate ?? 'Pendente'}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.status}</TableCell>
                  <TableCell className="text-gray-700 dark:text-gray-200">{rental.notes ?? 'N/A'}</TableCell>
                  <TableCell className="text-right">
                    <Button
                      variant="outline"
                      size="sm"
                      className="mr-2 dark:bg-gray-600 dark:text-gray-50 dark:border-gray-500 dark:hover:bg-gray-500"
                      onClick={() => handleEditClick(rental)}
                    >
                      Editar
                    </Button>
                    <Button
                      variant="destructive"
                      size="sm"
                      className="dark:bg-red-700 dark:text-red-50 dark:hover:bg-red-600"
                      onClick={() => handleDeleteRental(rental.id)}
                    >
                      Excluir
                    </Button>
                  </TableCell>
                </TableRow>
              ))
            ) : (
              <TableRow className="dark:hover:bg-gray-700 dark:border-gray-700">
                <TableCell colSpan={9} className="h-24 text-center text-gray-700 dark:text-gray-300">
                  Nenhuma locação encontrada.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {/* Diálogo para Adicionar Locação */}
      <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
        <DialogTrigger asChild>
          <Button className="dark:bg-blue-600 dark:text-white dark:hover:bg-blue-700">Adicionar Nova Locação</Button>
        </DialogTrigger>
        <DialogContent className="sm:max-w-[600px] dark:bg-gray-800 dark:text-gray-50 dark:border-gray-700">
          <DialogHeader>
            <DialogTitle className="dark:text-gray-50">Adicionar Nova Locação</DialogTitle>
            <DialogDescription className="dark:text-gray-300">
              Preencha os dados da nova locação.
            </DialogDescription>
          </DialogHeader>
          <div className="grid grid-cols-2 gap-4 py-4">
            <div className="grid items-center gap-1.5">
              <Label htmlFor="newRentalPersonId" className="dark:text-gray-200">Pessoa</Label>
              <Select
                onValueChange={setNewRentalPersonId}
                value={newRentalPersonId}
              >
                <SelectTrigger id="newRentalPersonId" className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  <SelectValue placeholder="Selecione uma pessoa" />
                </SelectTrigger>
                <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  {peopleOptions.map((person) => (
                    <SelectItem key={person.id} value={person.id}>
                      {person.name} ({person.department})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid items-center gap-1.5">
              <Label htmlFor="newRentalEquipmentId" className="dark:text-gray-200">Equipamento</Label>
              <Select
                onValueChange={setNewRentalEquipmentId}
                value={newRentalEquipmentId}
              >
                <SelectTrigger id="newRentalEquipmentId" className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  <SelectValue placeholder="Selecione um equipamento" />
                </SelectTrigger>
                <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  {equipmentOptions.map((eq) => (
                    <SelectItem key={eq.id} value={eq.id}>
                      {eq.name} ({eq.serialNumber ?? 'S/N'})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="grid items-center gap-1.5">
              <Label htmlFor="newRentalRentDate" className="dark:text-gray-200">Data Locação</Label>
              <Input
                id="newRentalRentDate"
                type="date"
                value={newRentalRentDate}
                onChange={(e) => setNewRentalRentDate(e.target.value)}
                className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
              />
            </div>
            <div className="grid items-center gap-1.5">
              <Label htmlFor="newRentalExpectedReturnDate" className="dark:text-gray-200">Devolução Prevista</Label>
              <Input
                id="newRentalExpectedReturnDate"
                type="date"
                value={newRentalExpectedReturnDate}
                onChange={(e) => setNewRentalExpectedReturnDate(e.target.value)}
                className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
              />
            </div>
            <div className="grid items-center gap-1.5">
              <Label htmlFor="newRentalActualReturnDate" className="dark:text-gray-200">Devolução Real (Opcional)</Label>
              <Input
                id="newRentalActualReturnDate"
                type="date"
                value={newRentalActualReturnDate}
                onChange={(e) => setNewRentalActualReturnDate(e.target.value)}
                className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
              />
            </div>
            <div className="grid items-center gap-1.5">
              <Label htmlFor="newRentalStatus" className="dark:text-gray-200">Status</Label>
              <Select
                onValueChange={setNewRentalStatus}
                value={newRentalStatus}
              >
                <SelectTrigger id="newRentalStatus" className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  <SelectValue placeholder="Selecione o status" />
                </SelectTrigger>
                <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                  <SelectItem value="alugado">Alugado</SelectItem>
                  <SelectItem value="devolvido">Devolvido</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="grid items-center gap-1.5 col-span-2">
              <Label htmlFor="newRentalNotes" className="dark:text-gray-200">Observações (Opcional)</Label>
              <Input
                id="newRentalNotes"
                value={newRentalNotes}
                onChange={(e) => setNewRentalNotes(e.target.value)}
                className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
              />
            </div>
          </div>
          <DialogFooter>
            <Button type="submit" onClick={handleAddRental} disabled={addingRental} className="dark:bg-blue-600 dark:text-white dark:hover:bg-blue-700">
              {addingRental ? 'Adicionando...' : 'Adicionar Locação'}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Diálogo para Editar Locação */}
      {currentRental && (
        <Dialog open={isEditDialogOpen} onOpenChange={setIsEditDialogOpen}>
          <DialogContent className="sm:max-w-[600px] dark:bg-gray-800 dark:text-gray-50 dark:border-gray-700">
            <DialogHeader>
              <DialogTitle className="dark:text-gray-50">Editar Locação</DialogTitle>
              <DialogDescription className="dark:text-gray-300">
                Altere os dados da locação e clique em salvar.
              </DialogDescription>
            </DialogHeader>
            <div className="grid grid-cols-2 gap-4 py-4">
              <div className="grid items-center gap-1.5">
                <Label htmlFor="editPersonId" className="dark:text-gray-200">Pessoa</Label>
                <Select
                  onValueChange={(value) => setCurrentRental({ ...currentRental, personId: value })}
                  value={currentRental.personId}
                >
                  <SelectTrigger id="editPersonId" className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    <SelectValue placeholder="Selecione uma pessoa" />
                  </SelectTrigger>
                  <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    {peopleOptions.map((person) => (
                      <SelectItem key={person.id} value={person.id}>
                        {person.name} ({person.department})
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="grid items-center gap-1.5">
                <Label htmlFor="editEquipmentId" className="dark:text-gray-200">Equipamento</Label>
                <Select
                  onValueChange={(value) => setCurrentRental({ ...currentRental, equipmentId: value })}
                  value={currentRental.equipmentId}
                >
                  <SelectTrigger id="editEquipmentId" className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    <SelectValue placeholder="Selecione um equipamento" />
                  </SelectTrigger>
                  <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    {equipmentOptions.map((eq) => (
                      <SelectItem key={eq.id} value={eq.id}>
                        {eq.name} ({eq.serialNumber ?? 'S/N'}) {currentRental.equipmentId === eq.id ? '(Atual)' : ''}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="grid items-center gap-1.5">
                <Label htmlFor="editRentDate" className="dark:text-gray-200">Data Locação</Label>
                <Input
                  id="editRentDate"
                  type="date"
                  value={currentRental.rentDate}
                  onChange={(e) => setCurrentRental({ ...currentRental, rentDate: e.target.value })}
                  className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
                />
              </div>
              <div className="grid items-center gap-1.5">
                <Label htmlFor="editExpectedReturnDate" className="dark:text-gray-200">Devolução Prevista</Label>
                <Input
                  id="editExpectedReturnDate"
                  type="date"
                  value={currentRental.expectedReturnDate}
                  onChange={(e) => setCurrentRental({ ...currentRental, expectedReturnDate: e.target.value })}
                  className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
                />
              </div>
              <div className="grid items-center gap-1.5">
                <Label htmlFor="editActualReturnDate" className="dark:text-gray-200">Devolução Real (Opcional)</Label>
                <Input
                  id="editActualReturnDate"
                  type="date"
                  value={currentRental.actualReturnDate ?? ''}
                  onChange={(e) => setCurrentRental({ ...currentRental, actualReturnDate: e.target.value || null })}
                  className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
                />
              </div>
              <div className="grid items-center gap-1.5">
                <Label htmlFor="editStatus" className="dark:text-gray-200">Status</Label>
                <Select
                  onValueChange={(value) => setCurrentRental({ ...currentRental, status: value })}
                  value={currentRental.status}
                >
                  <SelectTrigger id="editStatus" className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    <SelectValue placeholder="Selecione o status" />
                  </SelectTrigger>
                  <SelectContent className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600">
                    <SelectItem value="alugado">Alugado</SelectItem>
                    <SelectItem value="devolvido">Devolvido</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div className="grid items-center gap-1.5 col-span-2">
                <Label htmlFor="editNotes" className="dark:text-gray-200">Observações (Opcional)</Label>
                <Input
                  id="editNotes"
                  value={currentRental.notes ?? ''}
                  onChange={(e) => setCurrentRental({ ...currentRental, notes: e.target.value || null })}
                  className="dark:bg-gray-700 dark:text-gray-50 dark:border-gray-600"
                />
              </div>
            </div>
            <DialogFooter>
              <Button type="submit" onClick={handleUpdateRental} disabled={editingRental} className="dark:bg-blue-600 dark:text-white dark:hover:bg-blue-700">
                {editingRental ? 'Salvando...' : 'Salvar Alterações'}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      )}
    </div>
  );
};

export default RentalManager;