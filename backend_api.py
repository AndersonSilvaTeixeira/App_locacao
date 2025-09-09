# backend_api.py

from flask import Flask, request, jsonify
from flask_cors import CORS
import pandas as pd
import numpy as np
import os
import uuid
from datetime import datetime

app = Flask(__name__)
CORS(app)

# --- Configuração de Caminhos ---
EXCEL_DIR = './' # Define o diretório onde os arquivos Excel serão salvos/lidos

# --- Definição das colunas esperadas para cada arquivo Excel ---
EXPECTED_COLUMNS = {
    'Locacoes.xlsx': ['id', 'personId', 'equipmentId', 'rentDate', 'expectedReturnDate', 'actualReturnDate', 'status', 'notes'],
    'Equipamentos.xlsx': ['id', 'name', 'serialNumber', 'status'],
    'Pessoas.xlsx': ['id', 'name', 'email', 'phone', 'department', 'role']
}

# --- Mapeamentos de Nomes de Colunas Alternativos do Excel para o Padrão Interno (camelCase) ---
COLUMN_MAPPINGS = {
    'Locacoes.xlsx': {
        'ID Locação': 'id', 'ID da Locação': 'id', 'ID': 'id', 'ID_Locacao': 'id',
        'Pessoa ID': 'personId', 'ID Pessoa': 'personId',
        'Equipamento ID': 'equipmentId', 'ID Equipamento': 'equipmentId',
        'Data Locação': 'rentDate', 'Data da Locação': 'rentDate',
        'Data Devolução Prevista': 'expectedReturnDate', 'Data da Devolução Prevista': 'expectedReturnDate',
        'Data Devolução Real': 'actualReturnDate', 'Data da Devolução Realizada': 'actualReturnDate',
        'Status': 'status',
        'Observações': 'notes', 'Notas': 'notes'
    },
    'Equipamentos.xlsx': {
        'ID Equipamento': 'id', 'ID': 'id',
        'Nome': 'name', 'Nome do Equipamento': 'name',
        'Número de Série': 'serialNumber', 'Serial': 'serialNumber',
        'Status': 'status', 'Status do Equipamento': 'status'
    },
    'Pessoas.xlsx': {
        'ID Pessoa': 'id', 'ID': 'id',
        'Nome': 'name', 'Nome da Pessoa': 'name', 'Nome Completo': 'name',
        'Email': 'email',
        'Telefone': 'phone',
        'Contato': 'phone', # Mapeamento para 'Contato'
        'Departamento': 'department', 'Setor': 'department',
        'Cargo': 'role', 'Função': 'role', 'Cargo Atual': 'role'
    }
}

# --- Funções Auxiliares para Inicializar, Carregar e Salvar Excel ---

def _initialize_excel_file(filename):
    """
    Verifica se o arquivo Excel existe no caminho especificado.
    Se não existir, cria um DataFrame vazio com as colunas esperadas e o salva.
    """
    filepath = os.path.join(EXCEL_DIR, filename)
    if not os.path.exists(filepath):
        print(f"Arquivo '{filename}' não encontrado. Criando com cabeçalhos padrão.")
        df = pd.DataFrame(columns=EXPECTED_COLUMNS.get(filename, []))
        save_excel(df, filename)

def save_excel(df, filename):
    """Salva um DataFrame em um arquivo Excel."""
    filepath = os.path.join(EXCEL_DIR, filename)
    df.to_excel(filepath, index=False) # index=False evita escrever a coluna de índice do Pandas no Excel

def load_excel(filename):
    """
    Carrega um DataFrame de um arquivo Excel, aplica mapeamentos de colunas,
    garante a existência de colunas esperadas e padroniza tipos de dados.
    """
    filepath = os.path.join(EXCEL_DIR, filename)
    
    df = pd.read_excel(filepath)
    
    # Renomeia colunas do DataFrame carregado para o padrão interno (camelCase)
    current_mapping = COLUMN_MAPPINGS.get(filename, {})
    df = df.rename(columns={k: v for k, v in current_mapping.items() if k in df.columns})
    
    # Garante que todas as colunas esperadas existam no DataFrame carregado,
    # adicionando-as com None se estiverem faltando.
    for col in EXPECTED_COLUMNS.get(filename, []):
        if col not in df.columns:
            df[col] = None

    # Tratamento específico para tipos de dados (datas) para Locacoes.xlsx
    if filename == 'Locacoes.xlsx':
        for col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
            if col in df.columns:
                # Usa dayfirst=True para interpretar DD/MM/YYYY do Excel
                df[col] = pd.to_datetime(df[col], errors='coerce', dayfirst=True)
    
    # Converte todos os valores NaN (Not a Number) e NaT (Not a Time) para None para compatibilidade JSON
    return df.replace({np.nan: None, pd.NaT: None})

# --- Funções Específicas para Carregar e Salvar DataFrames ---
def load_rentals():
    return load_excel('Locacoes.xlsx')

def save_rentals(df):
    save_excel(df, 'Locacoes.xlsx')

def load_equipments():
    return load_excel('Equipamentos.xlsx')

def save_equipments(df):
    save_excel(df, 'Equipamentos.xlsx')

def load_people():
    return load_excel('Pessoas.xlsx')

def save_people(df):
    save_excel(df, 'Pessoas.xlsx')

# --- Funções Auxiliares para Manipulação de Dados de Request ---
def get_json_data_or_error():
    """Tenta obter os dados JSON da requisição, retornando erro se falhar."""
    try:
        data = request.json
        if not isinstance(data, dict):
            return {"message": "Corpo da requisição inválido. Esperado um objeto JSON."}, 400
        return data, None # Retorna dados e None para erro
    except Exception as e:
        return {"message": f"Erro ao processar o corpo da requisição: {e}"}, 400

# --- Rotas da API para Locações (Rentals) ---

@app.route('/api/rentals', methods=['GET'])
def get_rentals():
    rentals_df = load_rentals()
    equipments_df = load_equipments()
    people_df = load_people()

    # Garante que as colunas de ID para merge são strings.
    for df_to_process, col_to_convert in [
        (rentals_df, 'equipmentId'), (rentals_df, 'personId'),
        (equipments_df, 'id'), (people_df, 'id')
    ]:
        if col_to_convert in df_to_process.columns:
            df_to_process[col_to_convert] = df_to_process[col_to_convert].apply(lambda x: str(x) if x is not None else None)

    # Mesclar dados de locações com informações de equipamentos e pessoas
    equip_cols_for_merge = ['id', 'name', 'serialNumber']
    existing_equip_cols = [col for col in equip_cols_for_merge if col in equipments_df.columns]
    
    people_cols_for_merge = ['id', 'name', 'email', 'phone', 'department', 'role']
    existing_people_cols = [col for col in people_cols_for_merge if col in people_df.columns]

    merged_df = pd.merge(rentals_df, 
                         equipments_df[existing_equip_cols].rename(columns={'id': 'equipmentMergeId'}),
                         left_on='equipmentId', right_on='equipmentMergeId', how='left',
                         suffixes=('', 'Equipment'))
    
    merged_df = pd.merge(merged_df, 
                         people_df[existing_people_cols].rename(columns={'id': 'personMergeId'}),
                         left_on='personId', right_on='personMergeId', how='left',
                         suffixes=('', 'Person'))

    # Renomear colunas mescladas para o formato esperado pelo frontend
    merged_df = merged_df.rename(columns={
        'name': 'equipmentName',
        'serialNumber': 'equipmentSerial',
        'namePerson': 'personName',
        'email': 'personEmail',
        'phone': 'personPhone',
        'department': 'personDepartment',
        'role': 'personRole'
    })

    # --- Lógica de Filtro/Busca ---
    search_query = request.args.get('search', '').lower().strip()
    
    if search_query:
        columns_to_search = ['id', 'personName', 'equipmentName', 'status', 'notes', 'rentDate', 'expectedReturnDate', 'actualReturnDate']
        
        mask = merged_df.apply(lambda row: 
            any(
                (str(row.get(k, '')).lower().find(search_query) != -1)
                for k in columns_to_search
            ), axis=1)
        
        merged_df = merged_df[mask]

    # Selecionar e ordenar as colunas finais para o output JSON
    final_cols_order = [
        'id', 'personId', 'personName', 'personDepartment', 'personEmail', 'personPhone', 'personRole',
        'equipmentId', 'equipmentName', 'equipmentSerial',
        'rentDate', 'expectedReturnDate', 'actualReturnDate', 'status', 'notes'
    ]
    
    # Filtra as colunas para incluir apenas as que realmente existem no DataFrame mesclado
    final_df_cols = [col for col in final_cols_order if col in merged_df.columns]
    final_df = merged_df[final_df_cols].copy()

    # Assegurar que as colunas de data estejam no formato DD/MM/YYYY
    for col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
        if col in final_df.columns and pd.api.types.is_datetime64_any_dtype(final_df[col]):
            final_df[col] = final_df[col].dt.strftime('%d/%m/%Y') # ALTERADO AQUI
    
    # Substitui NaN/NaT por None para JSON serialização final
    final_df = final_df.replace({np.nan: None, pd.NaT: None})

    return jsonify(final_df.to_dict(orient='records'))


@app.route('/api/rentals/<rental_id>', methods=['GET'])
def get_rental(rental_id):
    df = load_rentals()
    df['id'] = df['id'].astype(str)
    rental = df[df['id'] == rental_id].to_dict(orient='records')
    if rental:
        for col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
            if col in rental[0] and pd.notna(rental[0][col]):
                rental[0][col] = rental[0][col].strftime('%d/%m/%Y') # ALTERADO AQUI
            else:
                rental[0][col] = None
        return jsonify(rental[0])
    return jsonify({"message": "Locação não encontrada"}), 404

@app.route('/api/rentals', methods=['POST'])
def add_rental():
    new_rental_data, error = get_json_data_or_error()
    if error:
        return jsonify(new_rental_data), error

    rentals_df = load_rentals()
    new_rental_data['id'] = 'LOC' + str(uuid.uuid4().hex)[:5].upper()

    for date_col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
        if date_col in new_rental_data and new_rental_data[date_col]:
            try:
                # Converte para datetime e depois formata para DD/MM/YYYY
                new_rental_data[date_col] = pd.to_datetime(new_rental_data[date_col]).strftime('%d/%m/%Y') # ALTERADO AQUI
            except ValueError:
                new_rental_data[date_col] = None
        else:
            new_rental_data[date_col] = None
    
    if 'notes' in new_rental_data and (new_rental_data['notes'] is None or str(new_rental_data['notes']).strip() == ''):
        new_rental_data['notes'] = None
    else:
         new_rental_data['notes'] = new_rental_data.get('notes')

    new_rental_df = pd.DataFrame([new_rental_data])
    for col in EXPECTED_COLUMNS['Locacoes.xlsx']:
        if col not in new_rental_df.columns:
            new_rental_df[col] = None

    rentals_df = pd.concat([rentals_df, new_rental_df], ignore_index=True)
    save_rentals(rentals_df)
    
    return jsonify(new_rental_data), 201

@app.route('/api/rentals/<rental_id>', methods=['PUT'])
def update_rental(rental_id):
    updated_rental_data, error = get_json_data_or_error()
    if error:
        return jsonify(updated_rental_data), error

    rentals_df = load_rentals()
    rentals_df['id'] = rentals_df['id'].astype(str)
    idx = rentals_df[rentals_df['id'] == rental_id].index
    
    if not idx.empty:
        for key, value in updated_rental_data.items():
            if key in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
                if value:
                    try:
                        # Converte para datetime e depois formata para DD/MM/YYYY
                        updated_rental_data[key] = pd.to_datetime(value).strftime('%d/%m/%Y') # ALTERADO AQUI
                    except ValueError:
                        updated_rental_data[key] = None
                else:
                    updated_rental_data[key] = None
            elif key == 'notes':
                updated_rental_data[key] = None if value is None or str(value).strip() == '' else value
            
        for col, value in updated_rental_data.items():
            if col in rentals_df.columns:
                rentals_df.loc[idx, col] = value
        
        save_rentals(rentals_df)
        
        updated_rental_record = rentals_df.loc[idx[0]].to_dict()
        for col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
            if col in updated_rental_record and pd.notna(updated_rental_record[col]):
                updated_rental_record[col] = updated_rental_record[col].strftime('%d/%m/%Y') # ALTERADO AQUI
            else:
                updated_rental_record[col] = None
        
        return jsonify(updated_rental_record)
    return jsonify({"message": "Locação não encontrada"}), 404

@app.route('/api/rentals/<rental_id>', methods=['DELETE'])
def delete_rental(rental_id):
    rentals_df = load_rentals()
    rentals_df['id'] = rentals_df['id'].astype(str)
    initial_rows = len(rentals_df)
    rentals_df = rentals_df[rentals_df['id'] != rental_id]
    if len(rentals_df) < initial_rows:
        save_rentals(rentals_df)
        return jsonify({"message": "Locação excluída com sucesso"}), 200
    return jsonify({"message": "Locação não encontrada"}), 404

# --- Rotas da API para Equipamentos (Equipments) ---

@app.route('/api/equipments', methods=['GET'])
def get_equipments_api():
    equipments_df = load_equipments()
    return jsonify(equipments_df.to_dict(orient='records'))

@app.route('/api/equipments/available', methods=['GET'])
def get_available_equipments():
    equipments_df = load_equipments()
    rentals_df = load_rentals()

    if 'status' not in rentals_df.columns:
        rentals_df['status'] = None
    if 'actualReturnDate' not in rentals_df.columns:
        rentals_df['actualReturnDate'] = None

    rentals_df['equipmentId'] = rentals_df['equipmentId'].astype(str)
    
    rented_equipment_ids = rentals_df[
        (~rentals_df['status'].isin(['devolvido', 'disponivel'])) & (pd.isna(rentals_df['actualReturnDate']))
    ]['equipmentId'].unique()

    equipments_df['id'] = equipments_df['id'].astype(str)

    if 'status' not in equipments_df.columns:
        equipments_df['status'] = None

    available_equipments_df = equipments_df[
        (~equipments_df['id'].isin(rented_equipment_ids)) &
        (equipments_df['status'] == 'Disponível')
    ]
    
    return jsonify(available_equipments_df.to_dict(orient='records'))


@app.route('/api/equipments', methods=['POST'])
def add_equipment():
    new_equipment_data, error = get_json_data_or_error()
    if error:
        return jsonify(new_equipment_data), error

    equipments_df = load_equipments()
    new_equipment_data['id'] = 'EQ' + str(uuid.uuid4().hex)[:5].upper()

    if 'serialNumber' in new_equipment_data and new_equipment_data['serialNumber'] is not None:
        try:
            new_equipment_data['serialNumber'] = int(new_equipment_data['serialNumber'])
        except (ValueError, TypeError):
            new_equipment_data['serialNumber'] = None
    else:
        new_equipment_data['serialNumber'] = None

    new_equipment_df = pd.DataFrame([new_equipment_data])
    for col in EXPECTED_COLUMNS['Equipamentos.xlsx']:
        if col not in new_equipment_df.columns:
            new_equipment_df[col] = None

    equipments_df = pd.concat([equipments_df, new_equipment_df], ignore_index=True)
    save_equipments(equipments_df)
    return jsonify(new_equipment_data), 201

@app.route('/api/equipments/<equipment_id>', methods=['PUT'])
def update_equipment(equipment_id):
    updated_equipment_data, error = get_json_data_or_error()
    if error:
        return jsonify(updated_equipment_data), error

    equipments_df = load_equipments()
    equipments_df['id'] = equipments_df['id'].astype(str)
    idx = equipments_df[equipments_df['id'] == equipment_id].index
    
    if not idx.empty:
        if 'serialNumber' in updated_equipment_data:
            value = updated_equipment_data['serialNumber']
            if value is not None:
                try:
                    updated_equipment_data['serialNumber'] = int(value)
                except (ValueError, TypeError):
                    updated_equipment_data['serialNumber'] = None
            else:
                updated_equipment_data['serialNumber'] = None
            
        for col, value in updated_equipment_data.items():
            if col in equipments_df.columns:
                equipments_df.loc[idx, col] = value
        
        save_equipments(equipments_df)
        return jsonify(equipments_df.loc[idx[0]].to_dict())
    return jsonify({"message": "Equipamento não encontrado"}), 404

@app.route('/api/equipments/<equipment_id>', methods=['DELETE'])
def delete_equipment(equipment_id):
    equipments_df = load_equipments()
    equipments_df['id'] = equipments_df['id'].astype(str)
    initial_rows = len(equipments_df)
    equipments_df = equipments_df[equipments_df['id'] != equipment_id]
    if len(equipments_df) < initial_rows:
        save_equipments(equipments_df)
        return jsonify({"message": "Equipamento excluído com sucesso"}), 200
    return jsonify({"message": "Equipamento não encontrada"}), 404

# --- Rotas da API para Pessoas (People) ---

@app.route('/api/people', methods=['GET'])
def get_people_api():
    people_df = load_people()
    return jsonify(people_df.to_dict(orient='records'))

@app.route('/api/people', methods=['POST'])
def add_person():
    new_person_data, error = get_json_data_or_error()
    if error:
        return jsonify(new_person_data), error

    people_df = load_people()
    new_person_data['id'] = 'PES' + str(uuid.uuid4().hex)[:5].upper()
    
    if 'phone' not in new_person_data or (new_person_data['phone'] is not None and str(new_person_data['phone']).strip() == ''):
        new_person_data['phone'] = None 

    new_person_df = pd.DataFrame([new_person_data])
    for col in EXPECTED_COLUMNS['Pessoas.xlsx']:
        if col not in new_person_df.columns:
            new_person_df[col] = None

    people_df = pd.concat([people_df, new_person_df], ignore_index=True)
    save_people(people_df)
    return jsonify(new_person_data), 201

@app.route('/api/people/<person_id>', methods=['PUT'])
def update_person(person_id):
    updated_person_data, error = get_json_data_or_error()
    if error:
        return jsonify(updated_person_data), error

    people_df = load_people()
    people_df['id'] = people_df['id'].astype(str)
    idx = people_df[people_df['id'] == person_id].index
    
    if not idx.empty:
        if 'phone' in updated_person_data and (updated_person_data['phone'] is not None and str(updated_person_data['phone']).strip() == ''):
            updated_person_data['phone'] = None
            
        for col, value in updated_person_data.items():
            if col in people_df.columns:
                people_df.loc[idx, col] = value
        save_people(people_df)
        return jsonify(people_df.loc[idx[0]].to_dict())
    return jsonify({"message": "Pessoa não encontrada"}), 404

@app.route('/api/people/<person_id>', methods=['DELETE'])
def delete_person(person_id):
    people_df = load_people()
    people_df['id'] = people_df['id'].astype(str)
    initial_rows = len(people_df)
    people_df = people_df[people_df['id'] != person_id]
    if len(people_df) < initial_rows:
        save_people(people_df)
        return jsonify({"message": "Pessoa excluída com sucesso"}), 200
    return jsonify({"message": "Pessoa não encontrada"}), 404

# --- Rota: Dashboard Stats ---
@app.route('/api/dashboard-stats', methods=['GET'])
def get_dashboard_stats():
    rentals_df = load_rentals()
    equipments_df = load_equipments()
    people_df = load_people()

    total_rentals = len(rentals_df)
    total_equipments = len(equipments_df)
    total_people = len(people_df)

    if 'status' not in rentals_df.columns:
        rentals_df['status'] = None
    if 'actualReturnDate' not in rentals_df.columns:
        rentals_df['actualReturnDate'] = None
        
    active_rentals = rentals_df[
        (rentals_df['status'] != 'devolvido') & (pd.isna(rentals_df['actualReturnDate']))
    ]
    
    active_rentals_count = len(active_rentals)

    rented_equipment_ids = active_rentals['equipmentId'].unique() if not active_rentals.empty else []
    
    if 'status' not in equipments_df.columns:
        equipments_df['status'] = None

    available_equipments_df = equipments_df[
        (~equipments_df['id'].isin(rented_equipment_ids)) &
        (equipments_df['status'] == 'Disponível')
    ]
    
    available_equipments_count = len(available_equipments_df)

    return jsonify({
        "totalRentals": total_rentals,
        "activeRentals": active_rentals_count,
        "totalEquipments": total_equipments,
        "availableEquipments": available_equipments_count,
        "totalPeople": total_people
    })

# --- Execução da Aplicação ---
if __name__ == '__main__':
    print("Verificando e/ou criando arquivos Excel com cabeçalhos padrão...")
    _initialize_excel_file('Locacoes.xlsx')
    _initialize_excel_file('Equipamentos.xlsx')
    _initialize_excel_file('Pessoas.xlsx')
    print("Arquivos Excel verificados/criados.")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
