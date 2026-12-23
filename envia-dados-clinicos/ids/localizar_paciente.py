import logging
from datetime import date
from time import sleep, time

from selenium.common.exceptions import (
    ElementClickInterceptedException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ids.excecoes import ErroLocalizacaoIds
from ids.seletores.atendimento_ids import (
    ID_BOTAO_CARREGAR,
    ID_DATA_ATENDIMENTO,
    JS_ABAS_ABERTAS,
    JS_ABRIR_MODULOS,
    JS_ABRIR_PROGRAMA_EXT,
    JS_ABRIR_LINHA,
    JS_BOTAO_CARREGAR,
    JS_CAMPO_DATA,
    JS_CLICAR_MODULO_ATENDIMENTO,
    JS_EXPANDIR_NAVEGACAO,
    JS_FECHAR_NOVIDADES,
    JS_FILTRAR_MENU,
    JS_MENU_TEM_CONSULTAS,
    JS_MODULOS_VISIVEIS,
    JS_TEXTOS_MENU,
    JS_CARREGANDO,
    JS_CLICAR_PROGRAMA,
    JS_CONFIRMAR_UNIDADE,
    JS_DEFINIR_DATA,
    JS_ESTADO_TELA,
    JS_RESPONDER_CONFIRMACAO,
    JS_TEXTO_CONFIRMACAO,
    JS_COLUNA_NOME,
    XPATH_CELULA_NOME,
    XPATH_LINHAS_GRID,
    XPATH_LINHAS_GRID_NOME,
)

TEMPO_ESPERA = 60
ESPERA_APOS_ATENDIMENTO = 5
ESPERA_APOS_CARREGAR = 3


class CriterioLocalizacao:
    def __init__(self, nome, data_atendimento):
        self.nome = nome
        self.data_atendimento = data_atendimento


def criterio_da_evolucao(evolucao):
    """Único lugar que escolhe com o que o paciente é procurado no IDS."""
    if not evolucao.nome:
        raise ErroLocalizacaoIds("A busca no IDS exige o nome do paciente.")
    return CriterioLocalizacao(
        evolucao.nome,
        evolucao.data_atendimento or date.today(),
    )


class LocalizadorPacienteIds:
    """Abre Atendimento de Consultas, filtra a data e localiza o nome na lista."""

    def __init__(self, sessao):
        self.sessao = sessao

    def listar_nomes(self, data_atendimento):
        self._abrir_lista(data_atendimento)
        return [nome for nome in (self._nome_da_linha(linha) for linha in self._linhas()) if nome]

    def localizar(self, criterio):
        logging.info(
            "Localização no IDS: data=%s, nome=%s",
            criterio.data_atendimento.strftime("%d/%m/%Y"),
            criterio.nome,
        )
        nomes = self.listar_nomes(criterio.data_atendimento)
        logging.info("Linhas visíveis na data: %s", len(nomes))
        for nome in nomes:
            logging.info("Linha: %s", nome)
        alvo = _normalizar(criterio.nome)
        linha = self._linha_pelo_nome(alvo)
        if linha is None:
            raise ErroLocalizacaoIds(
                f"Paciente não encontrado na lista de {criterio.data_atendimento.strftime('%d/%m/%Y')}: "
                f"{criterio.nome}."
            )
        antes = self._estado_tela()
        logging.info("Duplo clique em %s", criterio.nome)
        self._duplo_clique(linha)
        if self._aguardar_ficha(antes):
            logging.info("A ficha abriu pelo duplo clique")
            return
        linha = self._linha_pelo_nome(alvo)
        if linha is not None:
            logging.info("A lista continuou aberta. Disparando a abertura no grid")
            resultado = self.sessao.navegador.execute_script(JS_ABRIR_LINHA, linha)
            logging.info("Abertura pelo grid: %s", resultado)
            if self._aguardar_ficha(antes):
                logging.info("A ficha abriu pelo grid")
                return
        raise ErroLocalizacaoIds(
            f"O duplo clique não abriu a ficha de {criterio.nome}."
        )

    def _linha_pelo_nome(self, nome_normalizado):
        for linha in self._linhas():
            if _normalizar(self._nome_da_linha(linha)) == nome_normalizado:
                return linha
        return None

    def _texto_confirmacao(self):
        try:
            return self.sessao.navegador.execute_script(JS_TEXTO_CONFIRMACAO) or ""
        except Exception:
            return ""

    def _dispensar_confirmacao_pendente(self):
        texto = self._texto_confirmacao()
        if not texto:
            return False
        logging.info("Confirmação pendente no IDS: %s", texto)
        self.sessao.navegador.execute_script(JS_RESPONDER_CONFIRMACAO, False)
        self._aguardar_carregamento(depois_de_clique=True)
        return True

    def _aguardar_ficha(self, estado_anterior):
        limite = time() + 20
        while time() < limite:
            if self._texto_confirmacao():
                logging.info("IDS pediu confirmação para visualizar o registro")
                self.sessao.navegador.execute_script(JS_RESPONDER_CONFIRMACAO, True)
                self._aguardar_carregamento(depois_de_clique=True)
                return True
            if self._esta_carregando():
                self._aguardar_carregamento(depois_de_clique=True)
                continue
            if self._estado_tela() != estado_anterior:
                return True
            sleep(0.3)
        return False

    def _estado_tela(self):
        try:
            return self.sessao.navegador.execute_script(JS_ESTADO_TELA) or ""
        except Exception:
            return ""

    def _abrir_programa(self, nomes):
        navegador = self.sessao.navegador
        self._preparar_modulo_atendimento()
        limite = time() + TEMPO_ESPERA
        while time() < limite:
            unidade = navegador.execute_script(JS_CONFIRMAR_UNIDADE) or ""
            if unidade == "confirmado":
                logging.info("Unidade de saúde confirmada")
                sleep(1)
                continue
            textos = navegador.execute_script(JS_TEXTOS_MENU) or []
            if not textos:
                sleep(0.5)
                continue
            logging.info("Itens do menu: %s", " | ".join(textos))
            if self._abrir_item(nomes):
                return
            logging.info("Buscando o programa de consultas no menu")
            campo = navegador.execute_script(JS_FILTRAR_MENU, nomes[0])
            if campo is None:
                break
            campo.send_keys("Atendimento")
            sleep(1)
            menu = navegador.execute_script(JS_TEXTOS_MENU) or []
            logging.info("Programas com Atendimento: %s", " | ".join(menu) or "nenhum")
            if self._abrir_item(nomes):
                return
            break
        abas = navegador.execute_script(JS_ABAS_ABERTAS) or []
        logging.info("Abas abertas: %s", " || ".join(abas) or "nenhuma")
        raise ErroLocalizacaoIds(
            "O programa de atendimento de consultas não abriu para este usuário."
        )

    def _preparar_modulo_atendimento(self):
        navegador = self.sessao.navegador
        self._aguardar_menu()
        self._fechar_novidades()
        if navegador.execute_script(JS_MENU_TEM_CONSULTAS):
            logging.info("O menu já está no módulo de atendimento.")
            return
        logging.info("Trocando o módulo do IDS para Atendimento.")
        navegador.execute_script(JS_ABRIR_MODULOS)
        limite = time() + 15
        while time() < limite and not navegador.execute_script(JS_MODULOS_VISIVEIS):
            sleep(0.3)
        if not navegador.execute_script(JS_MODULOS_VISIVEIS):
            raise ErroLocalizacaoIds("O botão de módulos do IDS não abriu a lista.")
        if navegador.execute_script(JS_CLICAR_MODULO_ATENDIMENTO) != "clicado":
            raise ErroLocalizacaoIds("O módulo Atendimento não apareceu na lista.")
        limite = time() + 20
        while time() < limite:
            self._fechar_novidades()
            if navegador.execute_script(JS_MENU_TEM_CONSULTAS):
                logging.info("Módulo Atendimento aberto.")
                return
            sleep(0.4)
        raise ErroLocalizacaoIds(
            "O módulo Atendimento abriu, mas Atendimento de Consultas não apareceu."
        )

    def _aguardar_menu(self):
        navegador = self.sessao.navegador
        limite = time() + 25
        while time() < limite:
            self._fechar_novidades()
            self._expandir_navegacao()
            textos = navegador.execute_script(JS_TEXTOS_MENU) or []
            if textos:
                logging.info("Menu carregado: %s", " | ".join(textos))
                return
            sleep(0.4)
        logging.info("O menu do IDS ainda não mostrou os programas.")

    def _fechar_novidades(self):
        try:
            resultado = self.sessao.navegador.execute_script(JS_FECHAR_NOVIDADES) or ""
        except Exception:
            return
        if resultado == "fechado":
            logging.info("Aviso de versão do IDS fechado.")
            sleep(0.4)

    def _expandir_navegacao(self):
        try:
            resultado = self.sessao.navegador.execute_script(JS_EXPANDIR_NAVEGACAO) or ""
        except Exception:
            return
        if resultado == "expandido":
            logging.info("Menu de navegação do IDS reaberto.")
            sleep(0.5)

    def _abrir_item(self, nomes):
        for nome in nomes:
            if not self._clicar_programa(nome):
                continue
            if self._aguardar_aba(nome, segundos=4):
                return True
            ext = self.sessao.navegador.execute_script(JS_ABRIR_PROGRAMA_EXT, nome) or ""
            logging.info("Abertura pelo ExtJS: %s", ext or "sem retorno")
            if self._aguardar_aba(nome, segundos=6):
                return True
            filhos = self.sessao.navegador.execute_script(JS_TEXTOS_MENU) or []
            logging.info("Menu depois do clique: %s", " | ".join(filhos) or "vazio")
            for filho in filhos:
                if filho == nome or "Consulta" not in filho:
                    continue
                if self._clicar_programa(filho) and self._aguardar_aba(filho, segundos=8):
                    return True
        return False

    def _clicar_programa(self, nome):
        elemento = self.sessao.navegador.execute_script(JS_CLICAR_PROGRAMA, nome)
        if not elemento:
            return False
        logging.info("Item do menu clicado: %s", nome)
        ActionChains(self.sessao.navegador).move_to_element(elemento).click().perform()
        return True

    def _aba_do_programa(self, aba, nome):
        texto = aba.replace("Fechar", "").strip()
        return texto == nome

    def _aguardar_aba(self, nome, segundos=15):
        limite = time() + segundos
        while time() < limite:
            abas = self.sessao.navegador.execute_script(JS_ABAS_ABERTAS) or []
            if any(self._aba_do_programa(aba, nome) for aba in abas):
                logging.info("Programa aberto: %s", nome)
                return True
            sleep(0.3)
        return False

    def _abrir_lista(self, data_atendimento):
        navegador = self.sessao.navegador
        logging.info("Abrindo Atendimento de Consultas")
        self._abrir_programa(("Atendimento de Consultas",))
        sleep(ESPERA_APOS_ATENDIMENTO)
        self._dispensar_confirmacao_pendente()

        texto_data = data_atendimento.strftime("%d/%m/%Y")
        digitos = data_atendimento.strftime("%d%m%Y")
        logging.info("Preenchendo a data %s", texto_data)
        campo = self._localizar(ID_DATA_ATENDIMENTO, JS_CAMPO_DATA, "campo Data")
        self._preencher_data(campo, texto_data, digitos)

        logging.info("Clicando em Carregar")
        carregar = self._localizar(ID_BOTAO_CARREGAR, JS_BOTAO_CARREGAR, "botão Carregar")
        self._clicar(carregar)
        self._aguardar_carregamento()
        if self._dispensar_confirmacao_pendente():
            self._clicar(carregar)
            self._aguardar_carregamento()

    def _linhas(self):
        pelo_caminho = self._tabelas_visiveis(XPATH_LINHAS_GRID)
        if pelo_caminho:
            return pelo_caminho
        return self._tabelas_visiveis(XPATH_LINHAS_GRID_NOME)

    def _tabelas_visiveis(self, xpath):
        linhas = []
        for linha in self.sessao.navegador.find_elements(By.XPATH, xpath):
            try:
                if linha.is_displayed():
                    linhas.append(linha)
            except StaleElementReferenceException:
                continue
        return linhas

    def _celula_nome(self, linha):
        coluna = self.sessao.navegador.execute_script(JS_COLUNA_NOME) or ""
        if coluna:
            celulas = linha.find_elements(By.CSS_SELECTOR, f"[data-columnid='{coluna}']")
            if celulas:
                return celulas[0]
        celulas = linha.find_elements(By.XPATH, XPATH_CELULA_NOME)
        return celulas[0] if celulas else None

    def _nome_da_linha(self, linha):
        celula = self._celula_nome(linha)
        if celula is None:
            return ""
        return _texto(celula)

    def _aguardar_carregamento(self, depois_de_clique=False):
        navegador = self.sessao.navegador
        limite = time() + (5 if depois_de_clique else 3)
        while time() < limite and not self._esta_carregando():
            if not depois_de_clique and self._linhas():
                break
            sleep(0.2)
        logging.info("Aguardando o IDS terminar de carregar")
        WebDriverWait(navegador, TEMPO_ESPERA).until(lambda _navegador: not self._esta_carregando())
        if depois_de_clique:
            return
        try:
            WebDriverWait(navegador, 8).until(lambda _navegador: self._linhas())
        except TimeoutException:
            logging.info("A lista terminou de carregar sem linhas visíveis")

    def _esta_carregando(self):
        try:
            return bool(self.sessao.navegador.execute_script(JS_CARREGANDO))
        except Exception:
            return False

    def _localizar(self, elemento_id, script, descricao):
        navegador = self.sessao.navegador

        def encontrado(_navegador):
            por_id = navegador.find_elements(By.ID, elemento_id)
            for elemento in por_id:
                try:
                    if elemento.is_displayed():
                        return elemento
                except StaleElementReferenceException:
                    continue
            return navegador.execute_script(script)

        elemento = WebDriverWait(navegador, TEMPO_ESPERA).until(encontrado)
        if elemento is None:
            raise ErroLocalizacaoIds(f"Não foi possível localizar o {descricao} no IDS.")
        logging.info("%s localizado: %s", descricao, elemento.get_attribute("id") or descricao)
        return elemento

    def _preencher_data(self, campo, texto_data, digitos):
        navegador = self.sessao.navegador
        valor = navegador.execute_script(JS_DEFINIR_DATA, campo, texto_data) or ""
        if _normalizar(valor) == _normalizar(texto_data):
            return
        self._clicar(campo)
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys(digitos)

    def _duplo_clique(self, elemento):
        navegador = self.sessao.navegador
        navegador.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", elemento
        )
        try:
            ActionChains(navegador).double_click(elemento).perform()
        except (ElementClickInterceptedException, StaleElementReferenceException):
            navegador.execute_script(
                """
                arguments[0].dispatchEvent(new MouseEvent('dblclick', {
                    bubbles: true, cancelable: true, view: window
                }));
                """,
                elemento,
            )

    def _clicar(self, elemento):
        try:
            self.sessao.navegador.execute_script(
                "arguments[0].scrollIntoView({block: 'center'}); arguments[0].click();",
                elemento,
            )
        except TimeoutException as erro:
            raise ErroLocalizacaoIds(f"Tempo esgotado ao navegar no IDS: {erro}") from erro


def _texto(elemento):
    texto = (elemento.text or "").strip()
    if texto:
        return texto
    return (elemento.get_attribute("textContent") or "").strip()


def _normalizar(texto):
    return " ".join((texto or "").split()).casefold()
