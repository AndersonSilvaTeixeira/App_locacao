import pandas as pd
import numpy as np
import os
import uuid
from datetime import datetime, timedelta
import time
import schedule
import threading
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager
from urllib.parse import quote

# --- 0. CONFIGURAÇÃO CENTRALIZADA ---
# Diretório base do script, para tornar os caminhos relativos
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Diretório para os arquivos Excel (sugestão: subpasta 'data')
EXCEL_DIR = os.path.join(BASE_DIR, 'data')
os.makedirs(EXCEL_DIR, exist_ok=True) # Garante que o diretório exista

# Diretório para o perfil do Chrome (para manter o login do WhatsApp Web)
CHROME_PROFILE_PATH = os.path.join(BASE_DIR, 'WhatsappSeleniumProfile')
os.makedirs(CHROME_PROFILE_PATH, exist_ok=True) # Garante que o diretório exista

# Diretório e arquivo de log
LOG_DIR = os.path.join(BASE_DIR, 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, "app_combinado.log")

# --- Configuração Centralizada de Logging ---
logging.basicConfig(
    level=logging.INFO, # Nível de log: INFO (informações gerais), DEBUG (detalhes minuciosos)
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'), # Salva logs em arquivo
        logging.StreamHandler() # Também exibe logs no console
    ]
)
logger = logging.getLogger(__name__) # Instância de logger para uso em toda a aplicação
logger.info("Configuração de logging centralizada inicializada.")

# --- Setup do Flask App ---
app = Flask(__name__)
CORS(app)

# --- Driver Selenium Compartilhado (global para a thread de automação) ---
SELENIUM_DRIVER = None
DRIVER_LOCK = threading.Lock() # Para sincronizar acesso ao driver entre threads (se necessário)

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
        logger.info(f"Arquivo '{filename}' não encontrado. Criando com cabeçalhos padrão.")
        df = pd.DataFrame(columns=EXPECTED_COLUMNS.get(filename, []))
        save_excel(df, filename)

def save_excel(df, filename):
    """Salva um DataFrame em um arquivo Excel."""
    filepath = os.path.join(EXCEL_DIR, filename)
    try:
        df.to_excel(filepath, index=False) # index=False evita escrever a coluna de índice do Pandas no Excel
    except Exception as e:
        logger.error(f"Erro ao salvar arquivo Excel '{filename}': {e}")
        raise # Re-raise para que o chamador saiba que a operação falhou

def load_excel(filename):
    """
    Carrega um DataFrame de um arquivo Excel, aplica mapeamentos de colunas,
    garante a existência de colunas esperadas e padroniza tipos de dados.
    """
    filepath = os.path.join(EXCEL_DIR, filename)
    try:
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
                    # Usa dayfirst=True para interpretar DD/MM/YYYY do Excel e erros='coerce' para NaT em caso de falha
                    df[col] = pd.to_datetime(df[col], errors='coerce', dayfirst=True)
        
        # Converte todos os valores NaN (Not a Number) e NaT (Not a Time) para None para compatibilidade JSON
        return df.replace({np.nan: None, pd.NaT: None})
    except FileNotFoundError:
        logger.error(f"Arquivo '{filename}' não encontrado em {filepath}. Certifique-se de que ele exista.")
        # Retorna um DataFrame vazio com as colunas esperadas se o arquivo não for encontrado
        return pd.DataFrame(columns=EXPECTED_COLUMNS.get(filename, []))
    except Exception as e:
        logger.error(f"Erro ao carregar arquivo Excel '{filename}': {e}")
        raise # Re-raise para que o chamador saiba que a operação falhou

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
        # Colunas para pesquisa textual (não datas)
        columns_to_search = ['id', 'personName', 'equipmentName', 'status', 'notes']
        
        mask = merged_df.apply(lambda row: 
            any(
                (str(row.get(k, '')).lower().find(search_query) != -1)
                for k in columns_to_search
            ) or \
            (
                # Tratamento especial para colunas de data na pesquisa
                any(
                    (pd.api.types.is_datetime64_any_dtype(row[k]) and 
                     row[k].strftime('%d/%m/%Y').lower().find(search_query) != -1)
                    for k in ['rentDate', 'expectedReturnDate', 'actualReturnDate'] if k in row and row[k] is not None
                )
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

    # Assegurar que as colunas de data estejam no formato DD/MM/YYYY para o JSON de resposta
    for col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
        if col in final_df.columns and pd.api.types.is_datetime64_any_dtype(final_df[col]):
            final_df[col] = final_df[col].dt.strftime('%d/%m/%Y')
    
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
            # Converte para string no formato DD/MM/YYYY para a resposta
            if col in rental[0] and pd.notna(rental[0][col]):
                rental[0][col] = pd.to_datetime(rental[0][col]).strftime('%d/%m/%Y')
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
                # Converte para datetime para armazenamento interno (excel)
                new_rental_data[date_col] = pd.to_datetime(new_rental_data[date_col])
            except ValueError:
                new_rental_data[date_col] = None
        else:
            new_rental_data[date_col] = None
    
    # Tratamento para 'notes'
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
    
    # Prepara os dados de resposta, formatando as datas para DD/MM/YYYY
    response_data = new_rental_data.copy()
    for date_col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
        if date_col in response_data and pd.notna(response_data[date_col]):
            response_data[date_col] = response_data[date_col].strftime('%d/%m/%Y')
        else:
            response_data[date_col] = None
    
    return jsonify(response_data), 201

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
                        # Converte para datetime para armazenamento interno (excel)
                        updated_rental_data[key] = pd.to_datetime(value)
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
        
        # Prepara os dados de resposta, formatando as datas para DD/MM/YYYY
        updated_rental_record = rentals_df.loc[idx[0]].to_dict()
        for col in ['rentDate', 'expectedReturnDate', 'actualReturnDate']:
            if col in updated_rental_record and pd.notna(updated_rental_record[col]):
                updated_rental_record[col] = updated_rental_record[col].strftime('%d/%m/%Y')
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
    
    # Filtra locações ativas: status diferente de 'devolvido' ou 'disponivel' E sem data de devolução real
    rented_equipment_ids = rentals_df[
        (~rentals_df['status'].isin(['devolvido', 'disponivel'])) & (pd.isna(rentals_df['actualReturnDate']))
    ]['equipmentId'].unique()

    equipments_df['id'] = equipments_df['id'].astype(str)

    if 'status' not in equipments_df.columns:
        equipments_df['status'] = None

    # Equipamentos disponíveis: IDs que não estão nas locações ativas E status 'Disponível'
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

    equipments_df['id'] = equipments_df['id'].astype(str) # Garante que os IDs são strings para comparação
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

# --- Funções de Automação do WhatsApp (adaptadas do segundo script) ---

def initialize_selenium_driver():
    """
    Inicializa o ChromeDriver e navega para o WhatsApp Web.
    Tenta logar ou carregar sessão existente e verifica o login.
    """
    global SELENIUM_DRIVER
    
    # Verifica se o driver já está inicializado e funcional
    if SELENIUM_DRIVER is not None:
        try:
            SELENIUM_DRIVER.current_url # Tenta acessar uma propriedade para verificar se o driver é válido
            logger.info("Driver já inicializado e responsivo. Reutilizando sessão.")
            return SELENIUM_DRIVER
        except Exception:
            logger.warning("Driver existente não é mais válido ou não respondeu. Reinicializando.")
            try:
                SELENIUM_DRIVER.quit()
            except Exception as e:
                logger.debug(f"Erro ao tentar fechar driver antigo: {e}")
            SELENIUM_DRIVER = None

    logger.info("Iniciando inicialização do ChromeDriver para automação de lembretes...")
    options = webdriver.ChromeOptions()
    # Argumento para carregar um perfil de usuário, o que permite manter o login do WhatsApp Web
    options.add_argument(f"user-data-dir={CHROME_PROFILE_PATH}")
    options.add_argument("--disable-gpu") # Recomendado para algumas configurações
    options.add_argument("--no-sandbox") # Necessário em alguns ambientes Linux/Docker
    options.add_argument("--disable-dev-shm-usage") # Necessário em alguns ambientes Linux/Docker
    options.add_argument("--headless") # Descomente SOMENTE DEPOIS que você conseguir logar no WhatsApp Web com sucesso.

    try:
        logger.debug("Tentando instalar ou verificar o ChromeDriver...")
        service = ChromeService(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        driver.implicitly_wait(5) # Espera implícita para elementos carregarem
        logger.info("ChromeDriver inicializado com sucesso.")
        
        logger.info("Navegando para o WhatsApp Web...")
        driver.get("https://web.whatsapp.com/")
        
        logger.debug("Pausa inicial de 5 segundos para carregamento visual da página.")
        time.sleep(5) 

        # --- Lógica Aprimorada de Detecção de Login ---
        try:
            # 1. Espera pelo painel lateral principal, que indica que o layout base do WhatsApp Web carregou.
            logger.info("Aguardando o carregamento do painel lateral do WhatsApp Web (pane-side)... (Até 3 minutos)")
            WebDriverWait(driver, 180).until( # 3 minutos para o layout carregar
                EC.presence_of_element_located((By.XPATH, '//*[@id="pane-side"]'))
            )
            logger.info("Painel lateral do WhatsApp Web detectado. Verificando login completo...")

            # 2. Agora, espera por um elemento que só aparece depois do login completo (a caixa de pesquisa de chats)
            logger.info("Aguardando a caixa de pesquisa de chats para confirmar o login... (Até mais 3 minutos)")
            
            # XPATHs alternativos para a caixa de pesquisa (mais robustos)
            chat_search_input_xpaths = [
                "/html/body/div[1]/div/div[1]/div[3]/div/div[3]/div/div[1]/div/div[2]/div", # XPATH fornecido por você
                '//div[@contenteditable="true"][@data-tab="3"]', # Comum
                '//div[@role="textbox"][contains(@title, "Pesquisar ou começar uma nova conversa") or contains(@title, "Search or start new chat") or contains(@title, "Pesquisar uma conversa") or contains(@title, "Search a chat")]' # Mais robusto por título (para diferentes idiomas)
            ]
            
            login_confirmed = False
            for xpath in chat_search_input_xpaths:
                try:
                    WebDriverWait(driver, 60).until( # Mais 1 minuto com cada alternativo
                        EC.presence_of_element_located((By.XPATH, xpath))
                    )
                    logger.info(f"Login no WhatsApp Web detectado e interface de chats carregada com sucesso (via XPATH: {xpath}).")
                    login_confirmed = True
                    break # Sai do loop se encontrar
                except Exception as e_xpath:
                    logger.debug(f"XPATH '{xpath}' falhou: {e_xpath}. Tentando o próximo.")
            
            if not login_confirmed:
                raise Exception("Não foi possível encontrar a caixa de pesquisa de chats. O login pode não ter sido concluído.")

            # 3. Tentar fechar pop-ups comuns que podem bloquear futuras interações
            try:
                # XPATHs comuns para botões de "OK", "Não agora", "Continuar" em pop-ups
                pop_up_button_xpath = "//button[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'continuar') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'ok') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'agora não') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'not now')]"
                
                logger.debug("Procurando por pop-ups de notificação/app para fechar... (Até 10 segundos)")
                pop_up_btn = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, pop_up_button_xpath))
                )
                pop_up_btn.click()
                logger.info("Pop-up de notificação/app fechado com sucesso.")
                time.sleep(2) # Pequena pausa após fechar o pop-up
            except:
                logger.debug("Nenhum pop-up de notificação/app encontrado ou botão não clicável no momento.")

        except Exception as e_general_login_fail:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            screenshot_path = os.path.join(LOG_DIR, f"login_falha_{timestamp}.png")
            driver.save_screenshot(screenshot_path)
            logger.error(f"Não foi possível confirmar o login no WhatsApp Web após várias tentativas. Pode ser que o QR Code não foi escaneado a tempo, a internet está lenta ou o WhatsApp Web mudou drasticamente. Erro: {e_general_login_fail}. Screenshot salvo em: {screenshot_path}", exc_info=True)
            logger.info("Fechando o driver devido à falha de login. Tente novamente.")
            driver.quit()
            return None # Retorna None se não conseguir inicializar/logar

    except Exception as e:
        logger.critical(f"Erro CRÍTICO ao inicializar ChromeDriver (problema com o driver ou navegador): {e}", exc_info=True)
        SELENIUM_DRIVER = None # Garante que o driver está None em caso de falha
        return None
    
    SELENIUM_DRIVER = driver # Atribui o driver globalmente após inicialização bem-sucedida
    return SELENIUM_DRIVER

def verify_and_send_reminders_task():
    """
    Carrega dados das planilhas, filtra locações alugadas e envia lembretes via WhatsApp Web.
    Esta função será chamada pelo agendador.
    """
    global SELENIUM_DRIVER

    # Adquire o lock antes de acessar/inicializar o driver para segurança
    with DRIVER_LOCK:
        if SELENIUM_DRIVER is None:
            logger.info("Driver não inicializado ou falhou na última tentativa. Tentando inicializar novamente para a execução de lembretes...")
            SELENIUM_DRIVER = initialize_selenium_driver() # Tenta inicializar novamente
            if SELENIUM_DRIVER is None:
                logger.warning("Não foi possível inicializar o driver. Saindo da execução atual de lembretes.")
                return

        logger.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Iniciando verificação de locações para lembretes...")
        try:
            # Usa as funções de carregamento que já estão configuradas com EXCEL_DIR
            df_locacoes = load_rentals()
            df_pessoas = load_people()
            df_equipamentos = load_equipments()

            # --- Verificação de colunas essenciais em Locacoes.xlsx ---
            required_locacoes_cols = ['id', 'personId', 'equipmentId', 'status', 'expectedReturnDate']
            for col in required_locacoes_cols:
                if col not in df_locacoes.columns:
                    logger.error(f"A coluna '{col}' não foi encontrada em Locacoes.xlsx. Verifique o nome da coluna na planilha. Abortando verificação de locações.")
                    return # Sai da função se a coluna crítica estiver faltando
            
            # Tratar o ID da pessoa na planilha de Pessoas para garantir compatibilidade
            if 'id' in df_pessoas.columns:
                df_pessoas['id'] = df_pessoas['id'].astype(str).str.strip()
            
            # Flexibilidade para nomes de coluna de contato ('Contato' ou 'phone')
            contact_column_found = False
            if 'Contato' in df_pessoas.columns:
                df_pessoas['Contato'] = df_pessoas['Contato'].astype(str).str.strip()
                contact_column_found = True
            elif 'phone' in df_pessoas.columns: # Caso a coluna seja 'phone'
                df_pessoas['Contato'] = df_pessoas['phone'].astype(str).str.strip()
                contact_column_found = True
            
            if not contact_column_found:
                logger.error("Nenhuma coluna 'Contato' ou 'phone' encontrada em Pessoas.xlsx. Verifique a planilha.")
                return

            logger.info("Filtrando locações com status 'alugado'...")
            # Criar uma cópia explícita para evitar SettingWithCopyWarning
            locacoes_alugadas = df_locacoes[df_locacoes['status'].astype(str).str.lower().str.strip() == 'alugado'].copy()

            if locacoes_alugadas.empty:
                logger.info("Nenhuma locação com status 'alugado' encontrada.")
                return

            # Garante que 'equipmentId' em locacoes_alugadas seja string para merge correto
            locacoes_alugadas['equipmentId'] = locacoes_alugadas['equipmentId'].astype(str).str.strip()

            # --- Verificação e tratamento de colunas em Equipamentos.xlsx ---
            if 'id' in df_equipamentos.columns:
                df_equipamentos['id'] = df_equipamentos['id'].astype(str).str.strip()
            else:
                logger.error("A coluna 'id' (do equipamento) não foi encontrada em Equipamentos.xlsx. Abortando verificação de locações.")
                return # Sai da função se a coluna crítica estiver faltando

            if 'name' in df_equipamentos.columns:
                df_equipamentos['name'] = df_equipamentos['name'].astype(str).str.strip()
            else:
                logger.error("A coluna 'name' (do equipamento) não foi encontrada em Equipamentos.xlsx. Abortando verificação de locações.")
                return # Sai da função se a coluna crítica estiver faltando


            # Juntar df_locacoes com df_equipamentos para obter o nome do equipamento
            locacoes_alugadas_com_equip = pd.merge(
                locacoes_alugadas,
                df_equipamentos[['id', 'name']], # Seleciona as colunas 'id' e 'name' de equipamentos
                left_on='equipmentId',
                right_on='id', # Faz o merge baseado na coluna 'id' do df_equipamentos
                how='left' # Usa left join para manter todas as locações alugadas
            )
            # Renomear a coluna 'name' do equipamento no merge
            locacoes_alugadas_com_equip = locacoes_alugadas_com_equip.rename(columns={'name': 'Nome_Equipamento_Merged'})

            # Assegurar que 'Nome_Equipamento' seja a coluna correta para usar
            if 'Nome_Equipamento_Merged' in locacoes_alugadas_com_equip.columns:
                locacoes_alugadas_com_equip['Nome_Equipamento'] = locacoes_alugadas_com_equip['Nome_Equipamento_Merged'].fillna('equipamento desconhecido')
            elif 'name_y' in locacoes_alugadas_com_equip.columns: # Caso o Pandas renomeie automaticamente
                locacoes_alugadas_com_equip['Nome_Equipamento'] = locacoes_alugadas_com_equip['name_y'].fillna('equipamento desconhecido')
            else:
                logger.warning("Coluna 'name' do equipamento não encontrada após o merge. Verifique o merge. Usando 'equipamento desconhecido'.")
                locacoes_alugadas_com_equip['Nome_Equipamento'] = 'equipamento desconhecido'


            logger.info(f"Encontradas {len(locacoes_alugadas_com_equip)} locações alugadas para processar (com info de equipamento).")
            for index, locacao in locacoes_alugadas_com_equip.iterrows():
                # Acessando o ID da locação via 'id_x' (resultado do merge)
                logger.debug(f"Processando locação ID: {locacao['id_x']}") 
                person_id = str(locacao['personId']).strip()
                expected_return_date = locacao['expectedReturnDate']
                equipment_id = locacao['equipmentId']
                nome_equipamento = locacao['Nome_Equipamento'] # Usando a coluna já tratada

                # Buscar informações da pessoa
                pessoa_info = df_pessoas[df_pessoas['id'] == person_id]

                if not pessoa_info.empty:
                    nome_pessoa = pessoa_info['name'].iloc[0]
                    contato_pessoa_raw = str(pessoa_info['Contato'].iloc[0]) # Mantém o contato original para log
                    
                    # --- CORREÇÃO APLICADA AQUI: REMOVE '.0' ANTES DE FILTRAR DÍGITOS ---
                    # Remove '.0' se presente (comum quando Excel lê número como float e converte para string)
                    temp_contact_str = contato_pessoa_raw.split('.')[0] if '.' in contato_pessoa_raw else contato_pessoa_raw
                    # Verifica se o número de contato é válido (remove não-dígitos e verifica tamanho mínimo)
                    apenas_digitos = "".join(filter(str.isdigit, temp_contact_str))
                    # --- FIM DA CORREÇÃO ---

                    if not apenas_digitos or len(apenas_digitos) < 8: # Mínimo de 8 dígitos para um número de telefone válido
                        logger.warning(f"AVISO: Contato para {nome_pessoa} (personId: {person_id}, Contato raw: '{contato_pessoa_raw}') é inválido ou ausente. Ignorando envio de mensagem.")
                        continue # Pula para a próxima locação

                    # Formatar o número do WhatsApp (adicionar código do país '55' para Brasil)
                    contato_formatado = "55" + apenas_digitos

                    # Formatar a data de retorno
                    try:
                        data_retorno_formatada = pd.to_datetime(expected_return_date).strftime('%d/%m/%Y')
                    except ValueError:
                        data_retorno_formatada = "data não especificada"
                        logger.warning(f"Data de retorno inválida para locação {locacao['id_x']} ('{expected_return_date}'). Usando 'data não especificada'.")

                    # --- MENSAGEM OTIMIZADA E MAIS AMIGÁVEL ---
                    mensagem = (
                        f"✨ Olá, {nome_pessoa}! Tudo bem?\n\n"
                        f"Este é um lembrete rápido sobre a sua locação.\n\n"
                        f"Estamos aguardando a devolução do equipamento:\n"
                        f"📦 *{nome_equipamento}*\n"
                        f"📅  *Data Prevista:* {data_retorno_formatada}\n"
                        f"🆔 *ID do Equipamento:* {equipment_id}\n"
                        f"�� *ID da Locação:* {locacao['id_x']}\n\n" # Usando 'id_x' para o ID da locação
                        f"Se você já realizou a devolução, por favor, desconsidere este aviso. Muito obrigado pela sua colaboração! 🙏"
                    )
                    # --- FIM DA MENSAGEM OTIMIZADA ---

                    logger.info(f"Preparando para enviar lembrete para {nome_pessoa} ({contato_formatado})...")

                    # --- Envio da mensagem via WhatsApp com Selenium ---
                    try:
                        # Codifica a mensagem para URL antes de passá-la para o driver.get()
                        encoded_mensagem = quote(mensagem) 
                        
                        logger.debug(f"Navegando para o link do WhatsApp: https://web.whatsapp.com/send?phone={contato_formatado}&text=<mensagem_ocultada_por_seguranca>")
                        SELENIUM_DRIVER.get(f"https://web.whatsapp.com/send?phone={contato_formatado}&text={encoded_mensagem}") 
                        time.sleep(5) # Aumentado para 5 segundos para a página de chat carregar completamente

                        input_box = None
                        # Tenta encontrar a caixa de mensagem com XPATHs comuns
                        message_box_xpaths = [
                            '//*[@id="main"]//div[@contenteditable="true"][@data-tab="10"]', # XPATH comum 1
                            '//*[@id="main"]//div[@role="textbox"]', # XPATH mais genérico
                            '//div[@contenteditable="true"][@spellcheck="true"]' # Outro XPATH comum
                        ]

                        for xpath in message_box_xpaths:
                            try:
                                logger.debug(f"Tentando encontrar caixa de mensagem com XPATH: '{xpath}'...")
                                input_box = WebDriverWait(SELENIUM_DRIVER, 15).until(
                                    EC.presence_of_element_located((By.XPATH, xpath))
                                )
                                logger.debug("Caixa de mensagem encontrada.")
                                break # Sai do loop se encontrar
                            except Exception as e_box:
                                logger.debug(f"Falha ao encontrar caixa de mensagem com XPATH '{xpath}': {e_box}")
                        
                        if input_box is None:
                            raise Exception("Nenhuma caixa de mensagem foi encontrada com os XPATHs tentados.")

                        # --- XPATHs para o botão de enviar (AGORA COM O XPATH DE ANDERSON EM PRIMEIRO!) ---
                        send_button_xpaths = [
                            "/html/body/div[1]/div/div[1]/div[3]/div/div[4]/div/footer/div[1]/div/span/div/div[2]/div/div[4]/button", # XPATH fornecido por Anderson
                            '//*[@data-icon="send"]', # Original
                            '//button[@aria-label="Enviar" or @data-testid="send"]', # Mais robusto por aria-label ou data-testid
                            '//span[@data-icon="send"]/ancestor::button' # Busca o span com o ícone e sobe para o button pai
                        ]
                        
                        send_button = None
                        for xpath in send_button_xpaths:
                            try:
                                logger.debug(f"Tentando encontrar botão de enviar com XPATH: '{xpath}'...")
                                send_button = WebDriverWait(SELENIUM_DRIVER, 20).until( # Aumentado para 20 segundos
                                    EC.element_to_be_clickable((By.XPATH, xpath))
                                )
                                logger.debug("Botão de enviar encontrado e clicável.")
                                break # Sai do loop se encontrar
                            except Exception as e_send_btn:
                                logger.debug(f"Falha ao encontrar botão de enviar com XPATH '{xpath}': {e_send_btn}")
                        
                        if send_button is None:
                            raise Exception("Nenhum botão de enviar foi encontrado com os XPATHs tentados.")

                        send_button.click()

                        logger.info(f"Mensagem enviada para {nome_pessoa} ({contato_formatado}) com sucesso!")
                        time.sleep(3) # Pequena pausa para garantir que a mensagem foi processada antes de continuar

                    except Exception as e:
                        logger.error(f"Erro ao enviar mensagem para {nome_pessoa} (contato: {contato_formatado}) via Selenium: {e}", exc_info=True)
                else:
                    logger.warning(f"Informações para personId '{person_id}' não encontradas na planilha de Pessoas.")

        except FileNotFoundError as e:
            logger.critical(f"Erro: Um dos arquivos de dados não foi encontrado. Verifique os caminhos. Erro: {e}", exc_info=True)
        except Exception as e:
            logger.critical(f"Ocorreu um erro inesperado durante a verificação e envio de lembretes: {e}", exc_info=True)
        finally:
            # O driver NÃO é fechado aqui para manter a sessão do WhatsApp Web ativa e reutilizá-la
            pass

def run_scheduler():
    """Função para executar o agendador em uma thread separada."""
    logger.info("Thread do agendador iniciada.")
    # Inicializa o driver do Selenium imediatamente quando a thread do agendador é iniciada
    global SELENIUM_DRIVER
    with DRIVER_LOCK: # Adquire o lock antes de inicializar o driver
        SELENIUM_DRIVER = initialize_selenium_driver()

    if SELENIUM_DRIVER:
        logger.info("Agendador configurado.")
        
        # --- AGENDAMENTO REAL (DESCOMENTE ESTES E COMENTE O DE TESTE PARA USO EM PRODUÇÃO) ---
        schedule.every().day.at("09:00").do(verify_and_send_reminders_task)
        schedule.every().day.at("12:00").do(verify_and_send_reminders_task)
        schedule.every().day.at("16:30").do(verify_and_send_reminders_task)

        # --- AGENDAMENTO PARA TESTES (descomente para testar rapidamente) ---
        #logger.info("Configurado para testar: executando a cada 1 minuto. COMENTE PARA USO EM PRODUÇÃO.")
        #schedule.every(1).minutes.do(verify_and_send_reminders_task)

        # Loop para manter o agendador rodando
        while True:
            schedule.run_pending()
            time.sleep(1) # Pausa de 1 segundo para não consumir 100% da CPU
    else:
        logger.critical("O driver do navegador não pôde ser inicializado para o agendador. O envio de lembretes não será executado.")

# --- Execução Principal da Aplicação ---
if __name__ == '__main__':
    logger.info("Iniciando a aplicação combinada de gestão e automação...")

    # 1. Inicializa os arquivos Excel
    logger.info("Verificando e/ou criando arquivos Excel com cabeçalhos padrão...")
    _initialize_excel_file('Locacoes.xlsx')
    _initialize_excel_file('Equipamentos.xlsx')
    _initialize_excel_file('Pessoas.xlsx')
    logger.info("Arquivos Excel verificados/criados.")
    
    # 2. Inicia o agendador do WhatsApp em uma thread separada
    # daemon=True fará com que a thread seja encerrada automaticamente quando o programa principal terminar
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True) 
    scheduler_thread.start()
    logger.info("Thread do agendador WhatsApp iniciada em segundo plano.")

    # 3. Inicia a API Flask na thread principal
    logger.info("Iniciando a API Flask...")
    try:
        # debug=True é útil para desenvolvimento, mas pode ser False em produção
        app.run(debug=True, host='0.0.0.0', port=5000)
    except KeyboardInterrupt:
        logger.info("Servidor Flask interrompido pelo usuário (Ctrl+C).")
    except Exception as e:
        logger.critical(f"Erro inesperado no servidor Flask: {e}", exc_info=True)
    finally:
        # Garante que o driver do Selenium seja fechado ao encerrar a aplicação
        logger.info("Encerrando driver do Selenium (se ativo)...")
        with DRIVER_LOCK:
            if SELENIUM_DRIVER:
                SELENIUM_DRIVER.quit()
                SELENIUM_DRIVER = None
        logger.info("Aplicação encerrada.")
        