import logging

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from configuracao.carregador_credenciais import CarregadorCredenciais
from ids.seletores.login_ids import (
    ID_BOTAO_ACESSAR,
    ID_BOTAO_CONFIRMAR_ACESSO,
    ID_INPUT_SENHA,
    ID_INPUT_USUARIO,
)

TEMPO_ESPERA_PADRAO = 60
CHAVES_IDS = ("url", "usuario", "senha")


class SessaoIds:
    """Abre o Chrome e autentica no IDS. A navegação clínica fica fora daqui."""

    def __init__(self, diretorio_credenciais, usuario=None, senha=None):
        carregador = CarregadorCredenciais(diretorio_credenciais)
        if (usuario or "").strip() and senha not in (None, ""):
            acesso = carregador.obter("ids", ("url",))
            self.url = acesso["url"]
            self.usuario = usuario.strip()
            self.senha = senha
        else:
            credenciais = carregador.obter("ids", CHAVES_IDS)
            self.url = credenciais["url"]
            self.usuario = credenciais["usuario"]
            self.senha = credenciais["senha"]
        self.navegador = None

    def iniciar_chrome(self):
        logging.info("--- Executando Navegador Google Chrome ---")
        opcoes = Options()
        opcoes.add_argument("--start-maximized")
        opcoes.add_argument("--force-device-scale-factor=0.8")

        self.navegador = webdriver.Chrome(options=opcoes)
        self.navegador.set_page_load_timeout(TEMPO_ESPERA_PADRAO)
        self.navegador.get(self.url)
        logging.info("Zoom da página em 80%.")
        logging.info("--- Chrome executado com sucesso ---")

    def encerrar_chrome(self):
        if self.navegador:
            logging.info("--- Encerrando o navegador Google Chrome ---")
            self.navegador.quit()
            self.navegador = None

    def salvar_tela(self, caminho):
        if not self.navegador:
            return False
        self.navegador.save_screenshot(caminho)
        logging.info("Tela salva em %s", caminho)
        return True

    def aguardar_clicavel(self, elemento_id, timeout=TEMPO_ESPERA_PADRAO):
        return WebDriverWait(self.navegador, timeout).until(
            EC.element_to_be_clickable((By.ID, elemento_id))
        )

    def preencher_campo(self, elemento_id, valor):
        campo = self.aguardar_clicavel(elemento_id)
        campo.click()
        campo.clear()
        campo.send_keys(valor)
        return campo

    def realizar_login(self):
        try:
            logging.info("--- Realizando Login no IDS ---")
            logging.info("Preenchendo usuário")
            self.preencher_campo(ID_INPUT_USUARIO, self.usuario)
            logging.info("Preenchendo senha")
            self.preencher_campo(ID_INPUT_SENHA, self.senha)
            logging.info("Clicando em Acessar")
            self.aguardar_clicavel(ID_BOTAO_ACESSAR).click()
            logging.info("Clicando em Confirmar acesso")
            self.aguardar_clicavel(ID_BOTAO_CONFIRMAR_ACESSO).click()
            logging.info("--- Login realizado com sucesso ---")
        except TimeoutException as erro:
            logging.error("Tempo esgotado ao aguardar elemento do login: %s", erro)
            raise
        except NoSuchElementException as erro:
            logging.error("Elemento não encontrado: %s", erro)
            raise
        except ElementClickInterceptedException as erro:
            logging.error("Interceptação de clique do elemento: %s", erro)
            raise
