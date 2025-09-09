// src/components/PersonManager.tsx

import React, { useState, useEffect, useCallback } from 'react'; // Importar useCallback
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter, DialogDescription } from './ui/dialog';

// Interface para definir a estrutura de uma Pessoa
interface Person {
  id: string;
  name: string;
  email: string;
  phone: string;
  department?: string; // Tornar opcional, se não for sempre obrigatório
  role?: string;       // Tornar opcional, se não for sempre obrigatório
}

// URL base da sua API Flask
const API_BASE_URL = 'http://192.168.0.75:5000/api'; // Certifique-se que esta URL está correta

function PersonManager(): JSX.Element {
  const [persons, setPersons] = useState<Person[]>([]);
  const [formData, setFormData] = useState<Person>({
    id: '',
    name: '',
    email: '',
    phone: '',
    department: '',
    role: '',
  });
  const [isModalOpen, setIsModalOpen] = useState<boolean>(false);
  const [isEditing, setIsEditing] = useState<boolean>(false);

  // Função para buscar pessoas do backend (READ)
  const fetchPersons = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/people`);
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      const data: Person[] = await response.json();
      setPersons(data);
    } catch (error) {
      console.error("Erro ao buscar pessoas:", error);
      // Aqui você pode adicionar um alerta ou mensagem para o usuário
      alert("Erro ao carregar pessoas. Verifique o console para mais detalhes.");
    }
  }, []); // Dependências vazias, pois só precisamos que ela seja criada uma vez

  // Carregar pessoas do backend ao montar o componente
  useEffect(() => {
    fetchPersons();
  }, [fetchPersons]); // Chamar fetchPersons quando o componente montar (ou quando fetchPersons mudar, embora com useCallback não mudará)

  // Função para lidar com a mudança nos campos do formulário
  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const { id, value } = e.target;
    setFormData((prev) => ({ ...prev, [id]: value }));
  };

  // Função para abrir o modal para adicionar nova pessoa
  const handleAddClick = () => {
    setFormData({ id: '', name: '', email: '', phone: '', department: '', role: '' }); // Limpa o formulário
    setIsEditing(false);
    setIsModalOpen(true);
  };

  // Função para abrir o modal para editar pessoa existente
  const handleEditClick = (person: Person) => {
    setFormData(person); // Preenche o formulário com os dados da pessoa
    setIsEditing(true);
    setIsModalOpen(true);
  };

  // Função para adicionar ou atualizar uma pessoa (CREATE/UPDATE)
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      let response;
      if (isEditing) {
        // Envia requisição PUT para atualizar
        response = await fetch(`${API_BASE_URL}/people/${formData.id}`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(formData),
        });
      } else {
        // Envia requisição POST para adicionar
        response = await fetch(`${API_BASE_URL}/people`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(formData),
        });
      }

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      await fetchPersons(); // Recarrega a lista de pessoas após a operação
      setIsModalOpen(false); // Fecha o modal
    } catch (error) {
      console.error("Erro ao salvar pessoa:", error);
      alert("Erro ao salvar pessoa. Verifique o console para mais detalhes.");
    }
  };

  // Função para remover uma pessoa (DELETE)
  const handleDelete = async (id: string) => {
    if (window.confirm('Tem certeza que deseja remover esta pessoa?')) {
      try {
        const response = await fetch(`${API_BASE_URL}/people/${id}`, {
          method: 'DELETE',
        });

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }

        await fetchPersons(); // Recarrega a lista após a exclusão
      } catch (error) {
        console.error("Erro ao remover pessoa:", error);
        alert("Erro ao remover pessoa. Verifique o console para mais detalhes.");
      }
    }
  };

  return (
    <div className="p-4">
      <h2 className="text-2xl font-bold mb-4">Gerenciamento de Pessoas</h2>

      {/* Botão para adicionar nova pessoa */}
      <Dialog open={isModalOpen} onOpenChange={setIsModalOpen}>
        <DialogTrigger asChild>
          <Button onClick={handleAddClick} className="mb-4">
            Adicionar Nova Pessoa
          </Button>
        </DialogTrigger>
        <DialogContent className="sm:max-w-[425px]">
          <DialogHeader>
            <DialogTitle>{isEditing ? 'Editar Pessoa' : 'Adicionar Pessoa'}</DialogTitle>
            <DialogDescription>
              {isEditing ? 'Altere os dados da pessoa aqui.' : 'Preencha os dados para adicionar uma nova pessoa.'}
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleSubmit} className="grid gap-4 py-4">
            <div className="grid grid-cols-4 items-center gap-4">
              <label htmlFor="name" className="text-right">Nome</label>
              <Input
                id="name"
                value={formData.name}
                onChange={handleChange}
                className="col-span-3"
                required
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <label htmlFor="email" className="text-right">Email</label>
              <Input
                id="email"
                type="email"
                value={formData.email}
                onChange={handleChange}
                className="col-span-3"
                required
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <label htmlFor="phone" className="text-right">Telefone</label>
              <Input
                id="phone"
                type="tel"
                value={formData.phone}
                onChange={handleChange}
                placeholder="Ex: (XX) XXXXX-XXXX"
                className="col-span-3"
                required
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <label htmlFor="department" className="text-right">Departamento</label>
              <Input
                id="department"
                value={formData.department}
                onChange={handleChange}
                className="col-span-3"
              />
            </div>
            <div className="grid grid-cols-4 items-center gap-4">
              <label htmlFor="role" className="text-right">Cargo</label>
              <Input
                id="role"
                value={formData.role}
                onChange={handleChange}
                className="col-span-3"
              />
            </div>
            <DialogFooter>
              <Button type="submit">
                {isEditing ? 'Salvar Alterações' : 'Adicionar Pessoa'}
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* Tabela de Pessoas */}
      <div className="overflow-x-auto">
        {persons.length > 0 ? (
          <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700 shadow-md rounded-lg">
            <thead className="bg-gray-50 dark:bg-gray-800">
              <tr>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Nome
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Email
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Telefone
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Departamento
                </th>
                <th scope="col" className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Cargo
                </th>
                <th scope="col" className="px-6 py-3 text-right text-xs font-medium text-gray-500 dark:text-gray-400 uppercase tracking-wider">
                  Ações
                </th>
              </tr>
            </thead>
            <tbody className="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
              {persons.map((person) => (
                <tr key={person.id} className="hover:bg-gray-50 dark:hover:bg-gray-800">
                  <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-gray-100">
                    {person.name}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                    {person.email}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                    {person.phone}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                    {person.department}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-300">
                    {person.role}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => handleEditClick(person)}
                      className="mr-2 text-blue-600 hover:text-blue-900 dark:text-blue-400 dark:hover:text-blue-200"
                    >
                      Editar
                    </Button>
                    <Button
                      variant="destructive"
                      size="sm"
                      onClick={() => handleDelete(person.id)}
                      className="text-red-600 hover:text-red-900 dark:text-red-400 dark:hover:text-red-200"
                    >
                      Remover
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-center text-gray-500 dark:text-gray-400 mt-8">Nenhuma pessoa cadastrada. Adicione uma nova pessoa para começar.</p>
        )}
      </div>
    </div>
  );
}

export default PersonManager;