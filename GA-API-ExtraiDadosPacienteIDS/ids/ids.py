import configparser
import logging
import os
from datetime import date
from time import sleep

from selenium import webdriver
from selenium.common.exceptions import (
    ElementClickInterceptedException,
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ids.excecoes import ErroConfigParser, ErroFluxoIds
from ids.idade import data_nascimento_por_idade, formatar_data
from ids.leitura_ficha import ler_data_hora
from ids.seletores.ids_ids import (
    CHECKBOXES_ATENDIMENTO,
    ID_BOTAO_ACESSAR,
    ID_BOTAO_CANCELAR,
    ID_BOTAO_CARREGAR,
    ID_BOTAO_CONFIRMAR_ACESSO,
    ID_DATA_ATENDIMENTO,
    ID_INPUT_CNS,
    ID_INPUT_SENHA,
    ID_INPUT_SEXO,
    ID_INPUT_DATA,
    ID_INPUT_HORA,
    ID_INPUT_TELEFONE,
    ID_INPUT_TELEFONE_CEL,
    ID_INPUT_USUARIO,
    ID_UN_SAUDE,
)
from ids.seletores.xpaths_ids import (
    XPATH_ATENDIMENTO_CONSULTAS,
    XPATH_CELULA_IDADE,
    XPATH_CELULA_NOME,
    XPATH_GRID_PACIENTES,
    XPATH_LINHAS_GRID,
    XPATH_LINHAS_GRID_NOME,
    XPATH_OPCOES_COMBO,
)

TEMPO_ESPERA_PADRAO = 60
TEMPO_ESPERA_DATA_HORA = 15
ESPERA_APOS_ATENDIMENTO = 5
ESPERA_APOS_CARREGAR = 3
DATA_ATENDIMENTO_TESTE = date(2026, 9, 21)
DATA_ATENDIMENTO_DIGITOS = "21092026"
TEXTO_UNIDADE_309 = "309 - INSTITUTO POLICLINICA DE PATO BRANCO"


class Ids:
    """Automação do IDS Saúde no Chrome."""

    def __init__(self, diretorio_credenciais):
        self.arquivo_credenciais = diretorio_credenciais
        self.configuracao_navegador = Options()
        self.navegador = None
        self._carregar_credenciais()

    def _carregar_credenciais(self):
        config = configparser.ConfigParser()

        try:
            if not os.path.isfile(self.arquivo_credenciais):
                raise ErroConfigParser(
                    f'Arquivo de credenciais não encontrado: "{self.arquivo_credenciais}"'
                )

            lidos = config.read(self.arquivo_credenciais, encoding="utf-8")
            if not lidos:
                raise ErroConfigParser(
                    f'Não foi possível ler "credenciais.ini": {self.arquivo_credenciais}'
                )

            self.url = config.get("ids", "url")
            self.usuario = config.get("ids", "usuario")
            self.senha = config.get("ids", "senha")
        except (configparser.Error, ErroConfigParser) as e:
            mensagem_erro = f'Erro ao tentar ler "credenciais.ini": {e}'
            logging.error(mensagem_erro)
            raise ErroConfigParser(mensagem_erro) from e

    def iniciar_chrome(self):
        logging.info("--- Executando Navegador Google Chrome ---")
        self.configuracao_navegador = Options()
        self.configuracao_navegador.add_argument("--start-maximized")
        self.configuracao_navegador.add_argument("--force-device-scale-factor=0.8")

        self.navegador = webdriver.Chrome(options=self.configuracao_navegador)
        self.navegador.set_page_load_timeout(TEMPO_ESPERA_PADRAO)
        self.navegador.get(self.url)
        logging.info("Zoom da página em 80%.")
        logging.info("--- Chrome executado com sucesso ---")

    def encerrar_chrome(self):
        if self.navegador:
            logging.info("--- Encerrando o navegador Google Chrome ---")
            self.navegador.quit()
            self.navegador = None

    def obter_navegador(self):
        return self.navegador

    def _aguardar_elemento_clicavel(self, elemento_id, timeout=TEMPO_ESPERA_PADRAO):
        return WebDriverWait(self.navegador, timeout).until(
            EC.element_to_be_clickable((By.ID, elemento_id))
        )

    def _preencher_campo(self, elemento_id, valor):
        campo = self._aguardar_elemento_clicavel(elemento_id)
        campo.click()
        campo.clear()
        campo.send_keys(valor)
        return campo

    def realizar_login(self):
        try:
            logging.info("--- Realizando Login no IDS ---")

            logging.info("Preenchendo usuário")
            self._preencher_campo(ID_INPUT_USUARIO, self.usuario)

            logging.info("Preenchendo senha")
            self._preencher_campo(ID_INPUT_SENHA, self.senha)

            logging.info("Clicando em Acessar")
            self._aguardar_elemento_clicavel(ID_BOTAO_ACESSAR).click()

            logging.info("Clicando em Confirmar acesso")
            self._aguardar_elemento_clicavel(ID_BOTAO_CONFIRMAR_ACESSO).click()

            logging.info("--- Login realizado com sucesso ---")
        except TimeoutException as e:
            logging.error(f"Tempo esgotado ao aguardar elemento do login: {e}")
            raise
        except NoSuchElementException as e:
            logging.error(f"Elemento não encontrado: {e}")
            raise
        except ElementClickInterceptedException as e:
            logging.error(f"Interceptação de clique do elemento: {e}")
            raise

    def filtrar_atendimentos_do_dia(self):
        try:
            logging.info("Abrindo Atendimento de Consultas")
            atendimento = WebDriverWait(self.navegador, TEMPO_ESPERA_PADRAO).until(
                EC.element_to_be_clickable((By.XPATH, XPATH_ATENDIMENTO_CONSULTAS))
            )
            self._clicar(atendimento)

            logging.info("Aguardando %s segundos", ESPERA_APOS_ATENDIMENTO)
            sleep(ESPERA_APOS_ATENDIMENTO)

            logging.info("Preenchendo a data de atendimento de teste: 21/09/2026")
            self._substituir_texto(ID_DATA_ATENDIMENTO, DATA_ATENDIMENTO_DIGITOS)

            logging.info("Clicando em Carregar")
            self._clicar(self._aguardar_elemento_clicavel(ID_BOTAO_CARREGAR))

            logging.info("Aguardando %s segundos", ESPERA_APOS_CARREGAR)
            sleep(ESPERA_APOS_CARREGAR)

            self._selecionar_unidade_309()
            self._marcar_checkboxes_atendimento()
            logging.info("--- Filtro de atendimentos do dia concluído ---")
        except TimeoutException as erro:
            logging.error("Tempo esgotado no filtro de atendimentos: %s", erro)
            raise
        except ErroFluxoIds:
            raise

    def coletar_pacientes(self, inserir):
        total = len(self._linhas_grid(informar=True))
        logging.info("Linhas de pacientes encontradas: %s", total)
        if not total:
            raise ErroFluxoIds(
                "Nenhuma linha de paciente no grid. "
                "O caminho absoluto da table[1] não estava no DOM."
            )
        for indice in range(1, total + 1):
            self._coletar_paciente_disponivel(indice, inserir)
            logging.info("Ficha fechada. Seguindo para o próximo paciente.")
        logging.info("Pacientes percorridos no grid: %s", total)

    def _coletar_paciente_disponivel(self, indice, inserir):
        for tentativa in range(1, 4):
            self._aguardar_grid_disponivel()
            linhas = self._linhas_grid()
            if indice > len(linhas):
                raise ErroFluxoIds(f"A table[{indice}] não voltou após fechar a ficha.")
            try:
                self._coletar_paciente(linhas[indice - 1], indice, inserir)
                return
            except StaleElementReferenceException:
                logging.info(
                    "Grid recarregado após cancelar. Aguardando a table[%s] de novo.",
                    indice,
                )
        raise ErroFluxoIds(f"Não foi possível reler a table[{indice}] após o cancelar.")

    def _aguardar_grid_disponivel(self):
        WebDriverWait(self.navegador, TEMPO_ESPERA_PADRAO).until(
            lambda navegador: self._linhas_grid()
        )
        sleep(1)

    def _linhas_grid(self, informar=False):
        pelo_caminho = self._tabelas_visiveis(XPATH_LINHAS_GRID)
        if pelo_caminho:
            if informar:
                logging.info("Linhas pelo caminho da table[1]: %s", len(pelo_caminho))
            return pelo_caminho
        pelo_nome = self._tabelas_visiveis(XPATH_LINHAS_GRID_NOME)
        if informar:
            logging.info(
                "Caminho absoluto da table[1] vazio. Linhas do grid Nome do Usuário: %s",
                len(pelo_nome),
            )
        return pelo_nome

    def _tabelas_visiveis(self, xpath):
        linhas = []
        for linha in self.navegador.find_elements(By.XPATH, xpath):
            try:
                if linha.is_displayed():
                    linhas.append(linha)
            except StaleElementReferenceException:
                continue
        return linhas

    def _coletar_paciente(self, linha, indice, inserir):
        nome = self._texto_celula(linha, XPATH_CELULA_NOME)
        idade = self._texto_celula(linha, XPATH_CELULA_IDADE)
        nascimento = data_nascimento_por_idade(idade, DATA_ATENDIMENTO_TESTE)
        if idade and nascimento is None:
            logging.warning(
                "Idade sem cálculo de data para %s: %s", nome, idade
            )
        logging.info(
            "table[%s]: %s | idade %s | nascimento %s",
            indice,
            nome,
            idade,
            formatar_data(nascimento),
        )

        logging.info("Duplo clique na table[%s]", indice)
        self._duplo_clique(linha)
        ficha = self._captar_ficha()
        logging.info(
            "Ficha da table[%s]: data %s | hora %s",
            indice,
            ficha["ds_data"],
            ficha["ds_hora"],
        )
        logging.info("Fechando a ficha da table[%s]", indice)
        self._clicar(self._aguardar_elemento_clicavel(ID_BOTAO_CANCELAR))
        WebDriverWait(self.navegador, TEMPO_ESPERA_PADRAO).until(
            EC.invisibility_of_element_located((By.ID, ID_INPUT_CNS))
        )
        logging.info("Aguardando o grid carregar após cancelar")
        self._aguardar_grid_disponivel()

        inserir(
            {
                "nm_paciente": nome,
                "dt_nascimento": nascimento,
                "ds_idade": idade,
                "nr_cns": ficha["nr_cns"],
                "ie_sexo": ficha["ie_sexo"],
                "nr_telefone": ficha["nr_telefone"],
                "nr_telefone_celular": ficha["nr_telefone_celular"],
                "ds_data": ficha["ds_data"],
                "ds_hora": ficha["ds_hora"],
                "dt_atendimento": DATA_ATENDIMENTO_TESTE,
            }
        )

    def _captar_ficha(self):
        WebDriverWait(self.navegador, TEMPO_ESPERA_PADRAO).until(
            EC.presence_of_element_located((By.ID, ID_INPUT_CNS))
        )
        data_hora = self._aguardar_data_hora()
        return {
            "nr_cns": self._valor_input(ID_INPUT_CNS),
            "ie_sexo": self._valor_input(ID_INPUT_SEXO),
            "nr_telefone": self._valor_input(ID_INPUT_TELEFONE),
            "nr_telefone_celular": self._valor_input(ID_INPUT_TELEFONE_CEL),
            "ds_data": data_hora["ds_data"],
            "ds_hora": data_hora["ds_hora"],
        }

    def _aguardar_data_hora(self):
        try:
            return WebDriverWait(self.navegador, TEMPO_ESPERA_DATA_HORA).until(
                lambda navegador: ler_data_hora(
                    navegador,
                    ID_INPUT_DATA,
                    ID_INPUT_HORA,
                    ID_INPUT_CNS,
                )
            )
        except TimeoutException as erro:
            raise ErroFluxoIds(
                "A ficha abriu, mas a data e a hora não ficaram disponíveis para leitura."
            ) from erro

    def _linha_por_record_id(self, record_id):
        for linha in self._linhas_grid():
            if self._record_id(linha) == record_id:
                return linha
        raise ErroFluxoIds(f"Linha do paciente não está mais visível: {record_id}")

    def _record_id(self, linha):
        for atributo in ("data-recordid", "data-recordindex", "id"):
            valor = linha.get_attribute(atributo)
            if valor:
                return valor
        return ""

    def _texto_celula(self, linha, xpath):
        celulas = linha.find_elements(By.XPATH, xpath)
        if not celulas:
            return ""
        return self._texto(celulas[0])

    def _rolar_grid(self):
        grid = self.navegador.find_element(By.XPATH, XPATH_GRID_PACIENTES)
        antes, depois = self.navegador.execute_script(
            """
            var grid = arguments[0];
            var scroller = grid.querySelector('.x-grid-view, .x-scroller') || grid;
            var antes = scroller.scrollTop;
            var linha = grid.querySelector('table');
            var passo = linha ? linha.offsetHeight : 28;
            scroller.scrollTop = antes + passo;
            return [antes, scroller.scrollTop];
            """,
            grid,
        )
        return depois > antes

    def _duplo_clique(self, elemento):
        self.navegador.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", elemento
        )
        try:
            ActionChains(self.navegador).double_click(elemento).perform()
        except ElementClickInterceptedException:
            self.navegador.execute_script(
                """
                arguments[0].dispatchEvent(new MouseEvent('dblclick', {
                    bubbles: true, cancelable: true, view: window
                }));
                """,
                elemento,
            )

    def _valor_input(self, elemento_id):
        campo = self.navegador.find_element(By.ID, elemento_id)
        return (campo.get_attribute("value") or self._texto(campo)).strip()

    def _substituir_texto(self, elemento_id, valor):
        campo = self._aguardar_elemento_clicavel(elemento_id)
        self._clicar(campo)
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys(valor)

    def _selecionar_unidade_309(self):
        logging.info("Abrindo a unidade de saúde")
        self._clicar(self._aguardar_elemento_clicavel(ID_UN_SAUDE))
        opcao = WebDriverWait(self.navegador, TEMPO_ESPERA_PADRAO).until(
            lambda navegador: self._opcao_unidade_309(navegador)
        )
        logging.info("Selecionando unidade: %s", self._texto(opcao))
        self._clicar(opcao)
        self._fechar_listas_abertas()
        logging.info("Unidade selecionada")

    def _opcao_unidade_309(self, navegador):
        alvo = self._normalizar(TEXTO_UNIDADE_309)
        for opcao in navegador.find_elements(By.XPATH, XPATH_OPCOES_COMBO):
            try:
                if not opcao.is_displayed():
                    continue
                texto = self._normalizar(self._texto(opcao))
            except StaleElementReferenceException:
                continue
            if alvo in texto:
                return opcao
        return None

    def _fechar_listas_abertas(self):
        sleep(1)
        if not self._lista_combo_visivel():
            return
        logging.info("Fechando a lista da unidade que continuou aberta")
        self.navegador.find_element(By.TAG_NAME, "body").send_keys(Keys.ESCAPE)
        sleep(1)

    def _lista_combo_visivel(self):
        for lista in self.navegador.find_elements(By.CSS_SELECTOR, "div.x-boundlist"):
            try:
                if lista.is_displayed():
                    return True
            except StaleElementReferenceException:
                continue
        return False

    def _marcar_checkboxes_atendimento(self):
        for nome, elemento_id in CHECKBOXES_ATENDIMENTO:
            logging.info("Conferindo checkbox: %s", nome)
            checkbox = WebDriverWait(self.navegador, TEMPO_ESPERA_PADRAO).until(
                EC.presence_of_element_located((By.ID, elemento_id))
            )
            if self._checkbox_marcado(checkbox):
                logging.info("Checkbox já estava marcado, sem clique: %s", nome)
                continue
            logging.info("Marcando checkbox: %s", nome)
            self._clicar(self._alvo_checkbox(checkbox))
            sleep(0.4)
            checkbox = self.navegador.find_element(By.ID, elemento_id)
            if not self._checkbox_marcado(checkbox):
                raise ErroFluxoIds(f'O checkbox "{nome}" não ficou marcado.')
            logging.info("Checkbox marcado: %s", nome)

    def _alvo_checkbox(self, elemento):
        try:
            if elemento.is_displayed():
                return elemento
        except StaleElementReferenceException:
            return elemento
        try:
            return elemento.find_element(
                By.XPATH, "./ancestor::*[contains(@class,'x-form-type-checkbox')][1]"
            )
        except NoSuchElementException:
            return elemento

    def _checkbox_marcado(self, elemento):
        elemento_id = elemento.get_attribute("id") or ""
        candidatos = [elemento]
        if "_id-" in elemento_id:
            prefixo = elemento_id.split("_id-")[0]
            for sufixo in ("-inputEl", "-innerWrapEl", "-boxLabelEl", "-bodyEl"):
                candidatos.extend(
                    self.navegador.find_elements(By.ID, f"{prefixo}_id{sufixo}")
                )
        for candidato in candidatos:
            if self._estado_marcado(candidato):
                return True
        try:
            elemento.find_element(
                By.XPATH, "./ancestor::*[contains(@class,'x-form-cb-checked')][1]"
            )
        except NoSuchElementException:
            return False
        return True

    def _estado_marcado(self, elemento):
        tipo = (elemento.get_attribute("type") or "").lower()
        if tipo == "checkbox" and elemento.is_selected():
            return True
        aria = (elemento.get_attribute("aria-checked") or "").lower()
        if aria == "true":
            return True
        classes = elemento.get_attribute("class") or ""
        return "x-form-cb-checked" in classes

    def _clicar(self, elemento):
        self.navegador.execute_script(
            "arguments[0].scrollIntoView({block: 'center'}); arguments[0].click();",
            elemento,
        )

    @staticmethod
    def _texto(elemento):
        texto = (elemento.text or "").strip()
        if texto:
            return texto
        return (elemento.get_attribute("textContent") or "").strip()

    @staticmethod
    def _normalizar(texto):
        return " ".join(
            (texto or "").replace("–", "-").replace("—", "-").split()
        ).casefold()
