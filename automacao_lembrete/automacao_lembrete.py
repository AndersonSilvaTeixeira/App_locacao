# 1. Importar bibliotecas necessárias
import pandas as pd
import schedule
import time
from datetime import datetime, timedelta
from selenium import webdriver
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from webdriver_manager.chrome import ChromeDriverManager # Para gerenciar o ChromeDriver
import logging
import os # Para criar diretórios e manipular caminhos
from urllib.parse import quote # Para codificar URLs (corrigir quebras de linha)

# --- 0. CONFIGURAÇÃO DE LOGGING ---
# Define o diretório para os logs
LOG_DIR = r"C:\App_locacao\automacao_lembrete\logs"
os.makedirs(LOG_DIR, exist_ok=True) # Cria o diretório 'logs' se não existir

LOG_FILE = os.path.join(LOG_DIR, "automacao_lembrete.log")

# Configura o logger
logging.basicConfig(
    level=logging.INFO, # Nível de log: INFO (informações gerais), DEBUG (detalhes minuciosos)
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE, encoding='utf-8'), # Salva logs em arquivo
        logging.StreamHandler() # Também exibe logs no console
    ]
)
logging.info("Configuração de logging inicializada.")


# 2. Caminhos dos arquivos (AJUSTE SE NECESSÁRIO)
CAMINHO_LOCACOES = r"C:\App_locacao\Locacoes.xlsx"
CAMINHO_PESSOAS = r"C:\App_locacao\Pessoas.xlsx" # CORREÇÃO AQUI
CAMINHO_EQUIPAMENTOS = r"C:\App_locacao\Equipamentos.xlsx" 

# 3. Configuração do Selenium
# AJUSTE O CAMINHO PARA O DIRETÓRIO ONDE O PERFIL DO CHROME SERÁ SALVO
CHROME_PROFILE_PATH = r"C:\App_locacao\automacao_lembrete\WhatsappSelenium"

DRIVER = None # Variável global para o driver do Selenium

def inicializar_driver():
    """
    Inicializa o ChromeDriver e navega para o WhatsApp Web.
    Tenta logar ou carregar sessão existente e verifica o login.
    """
    global DRIVER
    if DRIVER is not None:
        logging.info("Driver já inicializado. Reutilizando sessão.")
        return DRIVER

    logging.info("Iniciando inicialização do ChromeDriver...")
    options = webdriver.ChromeOptions()
    # Argumento para carregar um perfil de usuário, o que permite manter o login do WhatsApp Web
    options.add_argument(f"user-data-dir={CHROME_PROFILE_PATH}")
    options.add_argument("--disable-gpu") # Recomendado para algumas configurações

    # --- ATENÇÃO: PARA O PRIMEIRO LOGIN, ESTA LINHA DEVE ESTAR COMENTADA! ---
    # Remova o '#' SOMENTE DEPOIS que você conseguir logar no WhatsApp Web.
    #options.add_argument("--headless")
    # ---------------------------------------------------------------------

    try:
        logging.debug("Tentando instalar ou verificar o ChromeDriver...")
        service = ChromeService(ChromeDriverManager().install())
        DRIVER = webdriver.Chrome(service=service, options=options)
        DRIVER.implicitly_wait(5) # Espera implícita para elementos carregarem (tempo menor aqui para não conflitar com WebDriverWait)
        logging.info("ChromeDriver inicializado com sucesso.")
        
        logging.info("Navegando para o WhatsApp Web...")
        DRIVER.get("https://web.whatsapp.com/")
        
        logging.debug("Pausa inicial de 5 segundos para carregamento visual da página.")
        time.sleep(5) 

        # --- Lógica Aprimorada de Detecção de Login ---
        try:
            # 1. Espera pelo painel lateral principal, que indica que o layout base do WhatsApp Web carregou.
            logging.info("Aguardando o carregamento do painel lateral do WhatsApp Web (pane-side)... (Até 3 minutos)")
            WebDriverWait(DRIVER, 180).until( # 3 minutos para o layout carregar
                EC.presence_of_element_located((By.XPATH, '//*[@id="pane-side"]'))
            )
            logging.info("Painel lateral do WhatsApp Web detectado. Verificando login completo...")

            # 2. Agora, espera por um elemento que só aparece depois do login completo (a caixa de pesquisa de chats)
            logging.info("Aguardando a caixa de pesquisa de chats para confirmar o login... (Até mais 3 minutos)")
            
            # XPATH fornecido por Anderson (absoluto, pode ser frágil mas vamos testar)
            chat_search_input_xpath = "/html/body/div[1]/div/div[1]/div[3]/div/div[3]/div/div[1]/div/div[2]/div"
            
            # XPATH alternativo para a caixa de pesquisa (geralmente mais robusto)
            # Pode ser um div com role="textbox" ou data-tab="3" (para campo de busca)
            alt_chat_search_input_xpath = '//div[@contenteditable="true"][@data-tab="3"]' 
            
            # Outro XPATH alternativo para a caixa de pesquisa, usando title (pode variar por idioma)
            alt_chat_search_input_xpath_title = '//div[@role="textbox"][contains(@title, "Pesquisar ou começar uma nova conversa") or contains(@title, "Search or start new chat")]'

            try:
                WebDriverWait(DRIVER, 120).until( # Dá mais 2 minutos para o login ser reconhecido
                    EC.presence_of_element_located((By.XPATH, chat_search_input_xpath))
                )
                logging.info("Login no WhatsApp Web detectado e interface de chats carregada com sucesso (via XPATH de Anderson).")
            except Exception as e_anderson_xpath:
                logging.warning(f"XPATH de Anderson falhou ({e_anderson_xpath}). Tentando XPATH alternativo 1 para a caixa de pesquisa... (Até 1 minuto)")
                try:
                    WebDriverWait(DRIVER, 60).until( # Mais 1 minuto com o alternativo 1
                        EC.presence_of_element_located((By.XPATH, alt_chat_search_input_xpath))
                    )
                    logging.info("Login no WhatsApp Web detectado e interface de chats carregada com sucesso (via XPATH alternativo 1).")
                except Exception as e_alt_xpath_1:
                    logging.warning(f"XPATH alternativo 1 falhou ({e_alt_xpath_1}). Tentando XPATH alternativo 2 (por título) para a caixa de pesquisa... (Até 1 minuto)")
                    WebDriverWait(DRIVER, 60).until( # Mais 1 minuto com o alternativo 2
                        EC.presence_of_element_located((By.XPATH, alt_chat_search_input_xpath_title))
                    )
                    logging.info("Login no WhatsApp Web detectado e interface de chats carregada com sucesso (via XPATH alternativo 2 - título).")


            # 3. Tentar fechar pop-ups comuns que podem bloquear futuras interações
            # (Isso é feito APÓS a confirmação do login principal, para não atrapalhar a detecção)
            try:
                # XPATHs comuns para botões de "OK", "Não agora", "Continuar" em pop-ups de notificação/download
                # Usando translate para tornar a busca case-insensitive e abranger diferentes textos de botão
                pop_up_button_xpath = "//button[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'continuar') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'ok') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'agora não') or contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'not now')]"
                
                logging.debug("Procurando por pop-ups de notificação/app para fechar... (Até 10 segundos)")
                pop_up_btn = WebDriverWait(DRIVER, 10).until(
                    EC.element_to_be_clickable((By.XPATH, pop_up_button_xpath))
                )
                pop_up_btn.click()
                logging.info("Pop-up de notificação/app fechado com sucesso.")
                time.sleep(2) # Pequena pausa após fechar o pop-up
            except:
                logging.debug("Nenhum pop-up de notificação/app encontrado ou botão não clicável no momento.")
                # Não há problema se não encontrar o pop-up, ele pode não aparecer para todos os usuários/sessões.

        except Exception as e_general_login_fail:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            screenshot_path = os.path.join(LOG_DIR, f"login_falha_{timestamp}.png")
            DRIVER.save_screenshot(screenshot_path)
            logging.error(f"Não foi possível confirmar o login no WhatsApp Web após várias tentativas. Pode ser que o QR Code não foi escaneado a tempo, a internet está lenta ou o WhatsApp Web mudou drasticamente. Erro: {e_general_login_fail}. Screenshot salvo em: {screenshot_path}", exc_info=True)
            logging.info("Fechando o driver devido à falha de login. Tente novamente.")
            DRIVER.quit()
            DRIVER = None
            return None # Retorna None se não conseguir inicializar/logar

    except Exception as e:
        logging.critical(f"Erro CRÍTICO ao inicializar ChromeDriver (problema com o driver ou navegador): {e}", exc_info=True)
        DRIVER = None # Garante que o driver está None em caso de falha
    return DRIVER

# 4. Função principal para verificar e enviar lembretes
def verificar_e_enviar_lembretes():
    """
    Carrega dados das planilhas, filtra locações alugadas e envia lembretes via WhatsApp Web.
    """
    global DRIVER
    if DRIVER is None:
        logging.info("Driver não inicializado ou falhou na última tentativa. Tentando inicializar novamente para a execução de lembretes...")
        DRIVER = inicializar_driver() # Tenta inicializar novamente
        if DRIVER is None:
            logging.warning("Não foi possível inicializar o driver. Saindo da execução atual de lembretes.")
            return

    logging.info(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Iniciando verificação de locações...")
    try:
        logging.debug(f"Carregando dados de locações de: {CAMINHO_LOCACOES}")
        df_locacoes = pd.read_excel(CAMINHO_LOCACOES)
        logging.debug(f"Carregando dados de pessoas de: {CAMINHO_PESSOAS}")
        df_pessoas = pd.read_excel(CAMINHO_PESSOAS)
        logging.debug(f"Carregando dados de equipamentos de: {CAMINHO_EQUIPAMENTOS}")
        df_equipamentos = pd.read_excel(CAMINHO_EQUIPAMENTOS) # Carrega a planilha de equipamentos

        # --- Verificação de colunas essenciais em Locacoes.xlsx ---
        required_locacoes_cols = ['id', 'personId', 'equipmentId', 'status', 'expectedReturnDate']
        for col in required_locacoes_cols:
            if col not in df_locacoes.columns:
                logging.error(f"A coluna '{col}' não foi encontrada em Locacoes.xlsx. Verifique o nome da coluna na planilha. Abortando verificação de locações.")
                return # Sai da função se a coluna crítica estiver faltando
        # --- FIM Verificação de colunas essenciais em Locacoes.xlsx ---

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
            logging.error("Nenhuma coluna 'Contato' ou 'phone' encontrada em Pessoas.xlsx. Verifique a planilha.")
            return

        logging.info("Filtrando locações com status 'alugado'...")
        # Criar uma cópia explícita para evitar SettingWithCopyWarning
        locacoes_alugadas = df_locacoes[df_locacoes['status'].astype(str).str.lower().str.strip() == 'alugado'].copy()

        if locacoes_alugadas.empty:
            logging.info("Nenhuma locação com status 'alugado' encontrada.")
            return

        # Garante que 'equipmentId' em locacoes_alugadas seja string para merge correto
        locacoes_alugadas['equipmentId'] = locacoes_alugadas['equipmentId'].astype(str).str.strip()

        # --- Verificação e tratamento de colunas em Equipamentos.xlsx (AJUSTADO PARA 'id' e 'name') ---
        # Verifica a coluna de ID do equipamento
        if 'id' in df_equipamentos.columns:
            df_equipamentos['id'] = df_equipamentos['id'].astype(str).str.strip()
        else:
            logging.error("A coluna 'id' (do equipamento) não foi encontrada em Equipamentos.xlsx. Verifique o nome da coluna na planilha. Abortando verificação de locações.")
            return # Sai da função se a coluna crítica estiver faltando

        # Verifica a coluna de Nome do equipamento
        if 'name' in df_equipamentos.columns:
            df_equipamentos['name'] = df_equipamentos['name'].astype(str).str.strip()
        else:
            logging.error("A coluna 'name' (do equipamento) não foi encontrada em Equipamentos.xlsx. Verifique o nome da coluna na planilha. Abortando verificação de locações.")
            return # Sai da função se a coluna crítica estiver faltando
        # --- FIM Verificação e tratamento de colunas em Equipamentos.xlsx ---


        # Juntar df_locacoes com df_equipamentos para obter o nome do equipamento
        locacoes_alugadas_com_equip = pd.merge(
            locacoes_alugadas,
            df_equipamentos[['id', 'name']], # Seleciona as colunas 'id' e 'name' de equipamentos
            left_on='equipmentId',
            right_on='id', # Faz o merge baseado na coluna 'id' do df_equipamentos
            how='left' # Usa left join para manter todas as locações alugadas
        )
        # Preencher 'name' do equipamento com um valor padrão se não for encontrado
        # O 'name' aqui é do df_equipamentos, que no merged dataframe se torna 'name_y' se houver 'name_x' da locacoes_alugadas
        # Para evitar confusão, vamos renomear a coluna 'name' do equipamento no merge
        locacoes_alugadas_com_equip = locacoes_alugadas_com_equip.rename(columns={'name': 'Nome_Equipamento_Merged'})

        # Assegurar que 'Nome_Equipamento' seja a coluna correta para usar
        # Se 'Nome_Equipamento_Merged' existe, usamos ela, senão fallback para 'name_y' ou 'name'
        if 'Nome_Equipamento_Merged' in locacoes_alugadas_com_equip.columns:
            locacoes_alugadas_com_equip['Nome_Equipamento'] = locacoes_alugadas_com_equip['Nome_Equipamento_Merged'].fillna('equipamento desconhecido')
        elif 'name_y' in locacoes_alugadas_com_equip.columns: # Caso o Pandas renomeie automaticamente
            locacoes_alugadas_com_equip['Nome_Equipamento'] = locacoes_alugadas_com_equip['name_y'].fillna('equipamento desconhecido')
        else:
            logging.warning("Coluna 'name' do equipamento não encontrada após o merge. Verifique o merge. Usando 'equipamento desconhecido'.")
            locacoes_alugadas_com_equip['Nome_Equipamento'] = 'equipamento desconhecido'


        logging.info(f"Encontradas {len(locacoes_alugadas_com_equip)} locações alugadas para processar (com info de equipamento).")
        for index, locacao in locacoes_alugadas_com_equip.iterrows():
            # Acessando o ID da locação via 'id_x'
            logging.debug(f"Processando locação ID: {locacao['id_x']}") 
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
                    logging.warning(f"AVISO: Contato para {nome_pessoa} (personId: {person_id}, Contato raw: '{contato_pessoa_raw}') é inválido ou ausente. Ignorando envio de mensagem.")
                    continue # Pula para a próxima locação

                # Formatar o número do WhatsApp (adicionar código do país '55' para Brasil)
                contato_formatado = "55" + apenas_digitos

                # Formatar a data de retorno
                try:
                    data_retorno_formatada = pd.to_datetime(expected_return_date).strftime('%d/%m/%Y')
                except ValueError:
                    data_retorno_formatada = "data não especificada"
                    logging.warning(f"Data de retorno inválida para locação {locacao['id_x']} ('{expected_return_date}'). Usando 'data não especificada'.")

                # --- MENSAGEM OTIMIZADA E MAIS AMIGÁVEL ---
                mensagem = (
                    f"✨ Olá, {nome_pessoa}! Tudo bem?\n\n"
                    f"Este é um lembrete rápido sobre a sua locação.\n\n"
                    f"Estamos aguardando a devolução do equipamento:\n"
                    f"📦 *{nome_equipamento}*\n"
                    f"📅  *Data Prevista:* {data_retorno_formatada}\n"
                    f"🆔 *ID do Equipamento:* {equipment_id}\n"
                    f"🔗 *ID da Locação:* {locacao['id_x']}\n\n" # Usando 'id_x' para o ID da locação
                    f"Se você já realizou a devolução, por favor, desconsidere este aviso. Muito obrigado pela sua colaboração! 🙏"
                )
                # --- FIM DA MENSAGEM OTIMIZADA ---

                logging.info(f"Preparando para enviar lembrete para {nome_pessoa} ({contato_formatado})...")

                # --- Envio da mensagem via WhatsApp com Selenium ---
                try:
                    # Codifica a mensagem para URL antes de passá-la para o DRIVER.get()
                    encoded_mensagem = quote(mensagem) 
                    
                    logging.debug(f"Navegando para o link do WhatsApp: https://web.whatsapp.com/send?phone={contato_formatado}&text=<mensagem_ocultada_por_seguranca>")
                    DRIVER.get(f"https://web.whatsapp.com/send?phone={contato_formatado}&text={encoded_mensagem}") 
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
                            logging.debug(f"Tentando encontrar caixa de mensagem com XPATH: '{xpath}'...")
                            input_box = WebDriverWait(DRIVER, 15).until(
                                EC.presence_of_element_located((By.XPATH, xpath))
                            )
                            logging.debug("Caixa de mensagem encontrada.")
                            break # Sai do loop se encontrar
                        except Exception as e_box:
                            logging.debug(f"Falha ao encontrar caixa de mensagem com XPATH '{xpath}': {e_box}")
                    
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
                            logging.debug(f"Tentando encontrar botão de enviar com XPATH: '{xpath}'...")
                            send_button = WebDriverWait(DRIVER, 20).until( # Aumentado para 20 segundos
                                EC.element_to_be_clickable((By.XPATH, xpath))
                            )
                            logging.debug("Botão de enviar encontrado e clicável.")
                            break # Sai do loop se encontrar
                        except Exception as e_send_btn:
                            logging.debug(f"Falha ao encontrar botão de enviar com XPATH '{xpath}': {e_send_btn}")
                    
                    if send_button is None:
                        raise Exception("Nenhum botão de enviar foi encontrado com os XPATHs tentados.")

                    send_button.click()

                    logging.info(f"Mensagem enviada para {nome_pessoa} ({contato_formatado}) com sucesso!")
                    time.sleep(3) # Pequena pausa para garantir que a mensagem foi processada antes de continuar

                except Exception as e:
                    logging.error(f"Erro ao enviar mensagem para {nome_pessoa} (contato: {contato_formatado}) via Selenium: {e}", exc_info=True)
            else:
                logging.warning(f"Informações para personId '{person_id}' não encontradas na planilha de Pessoas.")

    except FileNotFoundError as e:
        logging.critical(f"Erro: Um dos arquivos de dados não foi encontrado. Verifique os caminhos: {CAMINHO_LOCACOES}, {CAMINHO_PESSOAS}, {CAMINHO_EQUIPAMENTOS}. Erro: {e}", exc_info=True)
    except Exception as e:
        logging.critical(f"Ocorreu um erro inesperado durante a verificação e envio de lembretes: {e}", exc_info=True)
    finally:
        # O driver NÃO é fechado aqui para manter a sessão do WhatsApp Web ativa e reutilizá-la
        pass


# --- Lógica principal de execução e agendamento ---
logging.info("Iniciando script de automação de lembretes.")
DRIVER = inicializar_driver() # Tenta inicializar o driver no início

if DRIVER: # Somente agenda se o driver foi inicializado com sucesso
    logging.info("Driver inicializado com sucesso. Configurando agendador.")
    
    # --- AGENDAMENTO REAL (DESCOMENTE ESTES E COMENTE O DE TESTE PARA USO EM PRODUÇÃO) ---
    schedule.every().day.at("09:00").do(verificar_e_enviar_lembretes)
    schedule.every().day.at("12:00").do(verificar_e_enviar_lembretes)
    schedule.every().day.at("16:30").do(verificar_e_enviar_lembretes)

    # --- AGENDAMENTO PARA TESTES (descomente para testar rapidamente) ---
    logging.info("Configurado para testar: executando a cada 1 minuto. COMENTE PARA USO EM PRODUÇÃO.")
    schedule.every(1).minutes.do(verificar_e_enviar_lembretes)


    logging.info(f"Agendador iniciado. Perfil do Chrome salvo em: {CHROME_PROFILE_PATH}")
    logging.info(f"Logs detalhados estão sendo gravados em: {LOG_FILE}")
    logging.info("Mantenha esta janela do terminal aberta. Pressione Ctrl+C para parar o script.")

    # Loop para manter o agendador rodando
    while True:
        schedule.run_pending()
        time.sleep(1) # Pausa de 1 segundo para não consumir 100% da CPU
else:
    logging.critical("O driver do navegador não pôde ser inicializado. O script de automação não será executado.")