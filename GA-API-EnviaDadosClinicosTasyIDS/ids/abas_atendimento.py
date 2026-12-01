import logging
import os
from time import sleep, time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from ids.excecoes import ErroLocalizacaoIds
from ids.seletores.abas_ids import (
    ABA_DADOS_CLINICOS,
    ABA_ENCAMINHAMENTOS,
    ABA_SAIDA,
    COLUNAS_ENCAMINHAMENTO,
    JS_ABA_ATIVA,
    JS_ABRIR_LISTA_COMBO,
    JS_CAMPO_POPUP,
    JS_CAMPO_SAIDA,
    JS_CLICAR_ABA,
    JS_CLICAR_ABA_PACIENTE,
    JS_CLICAR_EDITAR_SAIDA,
    JS_CLICAR_INCLUIR_PAINEL,
    JS_CLICAR_BOTAO_NO_TEXTO,
    JS_CLICAR_GRAVAR_RODAPE,
    JS_CLICAR_INCLUIR_REGULACAO,
    JS_CLICAR_SALVAR,
    JS_DEFINIR_TEXTO,
    JS_ESTADO_SAIDA,
    JS_FECHAR_JANELA,
    JS_GARANTIR_CAIXA,
    JS_GRADE_ENCAMINHAMENTOS,
    JS_LER_JANELA,
    JS_LISTAR_ABAS,
    JS_PAGINA_CONTEM,
    JS_PREENCHER_ANAMNESE,
    JS_CAMPO_ROTULO,
    JS_ROTULOS_CURTOS,
    JS_SELECIONAR_COMBO,
    JS_TEXTO_CAIXA,
    JS_ROTULOS_VISIVEIS,
    ROTULOS_DADOS_CLINICOS,
)
from ids.seletores.atendimento_ids import JS_CARREGANDO
from dominio.destino_clinico import destino_clinico, linhas_de_alta
from mapeamento.de_para import (
    CID_PADRAO_IDS,
    CID_PADRAO_TEXTO,
    ESPECIALIDADE_CARDIOLOGIA_IDS,
    SAIDA_SEM_ENCAMINHAMENTO_IDS,
)

TEMPO_ESPERA = 60
PAUSA_TELA = 1


class NavegadorAbasIds:
    """Entra em Dados Clínicos, Saída e Encaminhamento. Fecha os popups sem gravar."""

    def __init__(self, sessao, diretorio_logs):
        self.sessao = sessao
        self.diretorio_logs = diretorio_logs

    def percorrer(self, nome_paciente, exames=None):
        self._abrir_aba_paciente(nome_paciente)
        self._abrir_aba(ABA_DADOS_CLINICOS)
        self._confirmar_dados_clinicos()
        self._salvar("aba_dados_clinicos.png")
        self._abrir_aba(ABA_SAIDA)
        self._salvar("aba_saida.png")
        self._abrir_incluir("Diagnóstico/CID")
        self._preencher_cid(None)
        self._salvar("popup_cid.png")
        self._pausar_tela("CID da saída")
        self._fechar_sem_gravar()
        self._abrir_aba(ABA_ENCAMINHAMENTOS, contem="Encaminham")
        self._ler_encaminhamentos()
        self._salvar("aba_encaminhamentos.png")
        self._abrir_incluir("Encaminhamentos")
        self._preencher_especialidade()
        self._preencher_conduta(exames)
        self._salvar("popup_encaminhamento.png")
        self._pausar_tela("Especialidade do encaminhamento")
        self._fechar_sem_gravar()

    def gravar_consulta(self, nome_paciente, exames, conduta):
        """Grava a consulta já mapeada. A receita chega dentro da conduta."""
        texto_exames = (exames or "").strip()
        texto_conduta = (conduta or "").strip()
        destino = destino_clinico(texto_exames, texto_conduta)
        if destino == "alta":
            self._gravar_alta(nome_paciente, texto_exames, texto_conduta)
            return
        if not texto_conduta:
            raise ErroLocalizacaoIds("A gravação precisa da nota clínica.")
        if not texto_exames:
            self._gravar_somente_nota(nome_paciente, texto_conduta)
            return
        self._janela_atendimento = self.sessao.navegador.current_window_handle
        self._abrir_aba_paciente(nome_paciente)
        self._abrir_aba(ABA_DADOS_CLINICOS)
        self._confirmar_dados_clinicos()
        self._preencher_anamnese(texto_conduta)
        self._salvar("anamnese_preenchida.png")
        self._gravar_cid()
        self._gravar_encaminhamento(texto_exames)
        self._voltar_atendimento(nome_paciente)
        self._gravar_rodape()
        logging.info("Consulta gravada no IDS: %s", nome_paciente)

    def _gravar_somente_nota(self, nome_paciente, conduta):
        logging.info("Sem encaminhamento liberado. Só a nota clínica será gravada.")
        self._janela_atendimento = self.sessao.navegador.current_window_handle
        self._abrir_aba_paciente(nome_paciente)
        self._abrir_aba(ABA_DADOS_CLINICOS)
        self._confirmar_dados_clinicos()
        self._preencher_anamnese(conduta)
        self._salvar("anamnese_preenchida.png")
        self._gravar_cid()
        self._gravar_rodape()
        logging.info("Nota clínica gravada no IDS: %s", nome_paciente)

    def _gravar_alta(self, nome_paciente, exames, conduta):
        linhas = linhas_de_alta(exames) or linhas_de_alta(conduta)
        observacoes = "\n".join(linhas)
        anamnese = conduta
        if _marca(observacoes) not in _compactar(anamnese):
            anamnese = "\n".join(parte for parte in (conduta, observacoes) if parte).strip()
        logging.info("Atendimento de alta. Encaminhamento e lista de espera não serão abertos.")
        self._janela_atendimento = self.sessao.navegador.current_window_handle
        self._abrir_aba_paciente(nome_paciente)
        self._abrir_aba(ABA_DADOS_CLINICOS)
        self._confirmar_dados_clinicos()
        self._preencher_anamnese(anamnese)
        self._salvar("anamnese_preenchida.png")
        self._gravar_cid(observacoes)
        self._definir_saida_sem_encaminhamento()
        self.sessao.navegador.switch_to.default_content()
        self._gravar_rodape()
        logging.info("Alta gravada no IDS: %s", nome_paciente)

    def _gravar_cid(self, observacoes=None):
        self._abrir_aba(ABA_SAIDA)
        self._salvar("aba_saida.png")
        if self._celula_contem("Z000") or self._celula_contem("EXAME MEDICO GERAL"):
            if observacoes:
                logging.info(
                    "CID Z000 já está na saída. As observações desta alta não serão regravadas."
                )
            else:
                logging.info("CID Z000 já está na saída. O popup não será incluído de novo.")
            return
        self._abrir_incluir("Diagnóstico/CID")
        self._preencher_cid(None)
        self._garantir_combo("Tipo da CID", "Principal", "Principal")
        self._garantir_combo("Situação", "Não", "Não Informado")
        caixa = self.sessao.navegador.execute_script(JS_GARANTIR_CAIXA, "Avaliado") or ""
        logging.info("Avaliado: %s", caixa)
        if caixa == "sem-caixa":
            raise ErroLocalizacaoIds("A caixa Avaliado não apareceu no CID.")
        if observacoes:
            self._preencher_observacoes(observacoes)
        self._salvar("cid_antes_gravar.png")
        dialogo = self._clicar_gravar_fechar()
        if dialogo:
            self._salvar("dialogo_cid.png")
            raise ErroLocalizacaoIds(f"O CID abriu um aviso e não foi confirmado: {dialogo[:180]}")
        logging.info("CID gravado e fechado")

    def _gravar_encaminhamento(self, exames):
        self._abrir_aba(ABA_ENCAMINHAMENTOS, contem="Encaminham")
        self._ler_encaminhamentos()
        if self._tem_cardiologia():
            logging.info("Encaminhamento 18 já está na grade. Nenhum encaminhamento novo será incluído.")
            return
        self._abrir_incluir("Encaminhamentos")
        self._preencher_especialidade()
        self._preencher_conduta(exames)
        self._salvar("encaminhamento_antes_gravar.png")
        dialogo = self._clicar_gravar_fechar()
        if "lista de espera" not in dialogo.casefold():
            dialogo = self._esperar_caixa(15, "lista de espera")
        self._salvar("confirmacao_lista.png")
        if "lista de espera" not in dialogo.casefold():
            raise ErroLocalizacaoIds(
                "A confirmação da lista de espera não apareceu. Sim não foi clicado."
            )
        self._clicar_na_caixa("lista de espera", "Sim")
        logging.info("Usuário confirmado na lista de espera")
        self._preencher_regulacao(exames)

    def _preencher_regulacao(self, exames):
        if not self._focar_texto("Justificativa", 40):
            self._salvar("regulacao_ausente.png")
            raise ErroLocalizacaoIds("A tela de regulação não abriu depois da lista de espera.")
        self._rolar_painel()
        self._logar_botoes()
        self._salvar("regulacao.png")
        justificativa = self._definir_rotulo("Justificativa", exames)
        observacao = self._definir_rotulo("Observação", exames)
        marca = _marca(exames)
        if marca not in _compactar(justificativa) or marca not in _compactar(observacao):
            self._salvar("regulacao_incompleta.png")
            raise ErroLocalizacaoIds("Justificativa ou observação não recebeu o texto do encaminhamento.")
        campo_prioridade = self._campo_rotulo("Prioridade")
        if not self._escolher_no_campo(campo_prioridade, "Prioridade", "BAIXA", "PRIORIDADE BAIXA"):
            self._salvar("regulacao_incompleta.png")
            raise ErroLocalizacaoIds("A prioridade baixa não foi selecionada. Incluir não foi clicado.")
        valor_prioridade = (campo_prioridade.get_attribute("value") or "").upper()
        if "BAIXA" not in valor_prioridade:
            self._salvar("regulacao_incompleta.png")
            raise ErroLocalizacaoIds("A prioridade não ficou baixa. Incluir não foi clicado.")
        logging.info("Prioridade ficou em %s", valor_prioridade)
        self._salvar("regulacao_preenchida.png")
        incluido = self.sessao.navegador.execute_script(JS_CLICAR_INCLUIR_REGULACAO) or ""
        logging.info("Incluir da regulação: %s", incluido)
        if incluido != "clicou":
            raise ErroLocalizacaoIds("O Incluir da regulação não foi encontrado.")
        sleep(PAUSA_TELA)
        salvo = self.sessao.navegador.execute_script(JS_CLICAR_SALVAR) or ""
        logging.info("Salvar da regulação: %s", salvo)
        self._aguardar_carregamento()
        self._salvar("apos_incluir.png")
        documentos = self._esperar_caixa(20, "documentos da lista")
        if documentos:
            self._clicar_na_caixa("documentos da lista", "Fechar")
            logging.info("Documentos da lista fechados")
        else:
            logging.info("O popup de documentos não apareceu. O Gravar do atendimento segue.")

    def _preencher_observacoes(self, texto):
        campo = self._campo_popup("Observações")
        atual = self.sessao.navegador.execute_script(JS_DEFINIR_TEXTO, campo, texto) or ""
        if _marca(texto) not in _compactar(atual):
            raise ErroLocalizacaoIds("As observações do CID não receberam o texto da alta.")
        logging.info("Observações do CID preenchidas")

    def _definir_saida_sem_encaminhamento(self):
        self._abrir_aba(ABA_SAIDA)
        self._rolar_painel()
        estado = self.sessao.navegador.execute_script(JS_ESTADO_SAIDA) or ""
        logging.info("Saída do atendimento: %s", estado)
        if estado == "sem-encaminhamento":
            logging.info("A saída já está em %s.", SAIDA_SEM_ENCAMINHAMENTO_IDS)
            return
        if estado != "encaminhado":
            self._salvar("saida_sem_encaminhamento.png")
            raise ErroLocalizacaoIds("A linha de saída do atendimento não apareceu.")
        self._editar_saida()
        campo = self._aguardar_campo_saida()
        if not self._escolher_no_campo(campo, "Saída de atendimento", "98", "SEM ENCAMINHAMENTO"):
            self._salvar("saida_sem_encaminhamento.png")
            raise ErroLocalizacaoIds(
                f"Não foi possível selecionar {SAIDA_SEM_ENCAMINHAMENTO_IDS}."
            )
        self._recusar_justificativa_de_alteracao()
        if self.sessao.navegador.execute_script(JS_LER_JANELA):
            dialogo = self._clicar_gravar_fechar()
            if dialogo and "justificativa de altera" in dialogo.casefold():
                self._salvar("justificativa_alteracao.png")
                raise ErroLocalizacaoIds(
                    "A tela Justificativa de alteração abriu. "
                    "Ela só entra quando a saída já tinha sido gravada. Nada foi confirmado."
                )
            if dialogo:
                self._salvar("saida_sem_encaminhamento.png")
                raise ErroLocalizacaoIds(
                    f"A saída abriu um aviso e não foi confirmada: {dialogo[:180]}"
                )
        self._aguardar_carregamento()
        self._recusar_justificativa_de_alteracao()
        if not self._celula_contem("SEM ENCAMINHAMENTO"):
            self._salvar("saida_sem_encaminhamento.png")
            raise ErroLocalizacaoIds(
                f"A saída não ficou em {SAIDA_SEM_ENCAMINHAMENTO_IDS}."
            )
        logging.info("Saída definida: %s", SAIDA_SEM_ENCAMINHAMENTO_IDS)

    def _editar_saida(self):
        resultado = self.sessao.navegador.execute_script(JS_CLICAR_EDITAR_SAIDA) or ""
        logging.info("Edição da saída: %s", resultado)
        if resultado == "clicou-icone" and self._campo_saida_apareceu(2):
            return
        linha = self._linha_saida()
        if linha is None:
            raise ErroLocalizacaoIds("Não foi possível abrir a saída para alterar.")
        ActionChains(self.sessao.navegador).double_click(linha).perform()
        logging.info("Linha da saída aberta")

    def _aguardar_campo_saida(self):
        campo = self._campo_saida_apareceu(20)
        if campo is not None:
            return campo
        self._salvar("saida_sem_encaminhamento.png")
        raise ErroLocalizacaoIds("O campo da saída de atendimento não apareceu.")

    def _campo_saida_apareceu(self, segundos):
        limite = time() + segundos
        while time() < limite:
            for rotulo in ("Saída de Atend.", "Encaminhamento", "Descrição"):
                campo = self.sessao.navegador.execute_script(JS_CAMPO_POPUP, rotulo)
                if campo is not None:
                    return campo
            campo = self.sessao.navegador.execute_script(JS_CAMPO_SAIDA)
            if campo is not None:
                return campo
            sleep(0.4)
        return None

    def _linha_saida(self):
        return self.sessao.navegador.execute_script(
            """
            function limpar(el) {
              return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
            }
            const linhas = [...document.querySelectorAll('table.x-grid-item')];
            return linhas.find((item) => {
              const texto = limpar(item).toUpperCase();
              const caixa = item.getBoundingClientRect();
              return caixa.width > 0 && caixa.height > 0
                && texto.indexOf('ENCAMINHADO PARA') !== -1;
            }) || null;
            """
        )

    def _recusar_justificativa_de_alteracao(self):
        aviso = self._esperar_caixa(4, "justificativa de altera")
        if not aviso:
            return
        self._salvar("justificativa_alteracao.png")
        raise ErroLocalizacaoIds(
            "A tela Justificativa de alteração abriu. "
            "Ela só entra quando a saída já tinha sido gravada. Nada foi confirmado."
        )

    def _preencher_anamnese(self, conduta):
        atual = self.sessao.navegador.execute_script(JS_PREENCHER_ANAMNESE, conduta) or ""
        if _marca(conduta) not in _compactar(atual):
            raise ErroLocalizacaoIds("A anamnese não recebeu a conduta do atendimento.")
        logging.info("Anamnese preenchida")

    def _gravar_rodape(self):
        self._aguardar_carregamento()
        resultado = self.sessao.navegador.execute_script(JS_CLICAR_GRAVAR_RODAPE) or ""
        logging.info("Gravar do atendimento: %s", resultado)
        if resultado != "clicou":
            raise ErroLocalizacaoIds("O Gravar do rodapé do atendimento não foi encontrado.")
        self._aguardar_carregamento()
        dialogo = self._esperar_caixa(25, "Imprimir Documentos")
        self._salvar("apos_gravar_atendimento.png")
        if "imprimir documentos" not in dialogo.casefold():
            raise ErroLocalizacaoIds(
                "O popup Imprimir Documentos não apareceu. Sair não foi clicado."
            )
        self._clicar_na_caixa("imprimir documentos", "Sair")
        logging.info("Impressão fechada em Sair")

    def _garantir_combo(self, rotulo, digitado, opcao):
        campo = self._campo_popup(rotulo)
        atual = (campo.get_attribute("value") or "").casefold()
        if opcao.casefold() in atual:
            logging.info("%s já está em %s", rotulo, atual)
            return
        if not self._escolher_no_campo(campo, rotulo, digitado, opcao):
            raise ErroLocalizacaoIds(f"Não foi possível selecionar {rotulo}: {opcao}.")

    def _escolher_combo(self, rotulo, digitado, opcao=None):
        campo = self._campo_popup(rotulo)
        if not self._escolher_no_campo(campo, rotulo, digitado, opcao):
            return False
        return True

    def _escolher_no_campo(self, campo, rotulo, digitado, opcao=None):
        self._rolar(campo)
        campo.click()
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys(digitado)
        sleep(PAUSA_TELA)
        aberto = self.sessao.navegador.execute_script(JS_ABRIR_LISTA_COMBO, campo, digitado) or ""
        logging.info("Lista de %s: %s", rotulo, aberto or "sem retorno")
        limite = time() + 12
        resultado = ""
        while time() < limite:
            resultado = self.sessao.navegador.execute_script(
                JS_SELECIONAR_COMBO, campo, opcao or digitado
            ) or ""
            if resultado.startswith("selecionou"):
                logging.info("Opção da lista: %s", resultado)
                sleep(PAUSA_TELA)
                return True
            sleep(0.4)
        logging.info("Seleção de %s: %s", rotulo, resultado or "sem retorno")
        opcao_clicada = self.sessao.navegador.execute_script(
            """
            const texto = String(arguments[0] || '').toLowerCase();
            function limpar(el) {
              return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
            }
            const candidatos = [...document.querySelectorAll('li, div, span, td, a, option')].filter((el) => {
              const caixa = el.getBoundingClientRect();
              if (caixa.width < 20 || caixa.height < 8 || caixa.height > 60) return false;
              const valor = limpar(el).toLowerCase();
              return valor.indexOf(texto) !== -1 && valor.length < 80;
            });
            if (!candidatos.length) return '';
            candidatos.sort((a, b) => limpar(a).length - limpar(b).length);
            candidatos[0].click();
            return limpar(candidatos[0]);
            """,
            opcao or digitado,
        ) or ""
        if opcao_clicada:
            logging.info("Opção clicada em %s: %s", rotulo, opcao_clicada)
            return True
        atual = (campo.get_attribute("value") or "").upper()
        alvo = (opcao or digitado).upper()
        if atual and (alvo in atual or (len(atual) >= 4 and atual in alvo)):
            logging.info("Campo %s permaneceu com %s", rotulo, atual)
            return True
        return False

    def _definir_rotulo(self, rotulo, texto):
        campo = self._campo_rotulo(rotulo)
        self._rolar(campo)
        atual = self.sessao.navegador.execute_script(JS_DEFINIR_TEXTO, campo, texto) or ""
        logging.info("Campo %s preenchido", rotulo)
        return atual

    def _campo_rotulo(self, rotulo):
        campo = WebDriverWait(self.sessao.navegador, TEMPO_ESPERA).until(
            lambda navegador: navegador.execute_script(JS_CAMPO_ROTULO, rotulo)
        )
        if campo is None:
            rotulos = self.sessao.navegador.execute_script(JS_ROTULOS_CURTOS) or []
            logging.info("Rótulos visíveis: %s", " | ".join(rotulos))
            raise ErroLocalizacaoIds(f"O campo {rotulo} não apareceu.")
        return campo

    def _clicar_gravar_fechar(self):
        resultado = self.sessao.navegador.execute_script(
            JS_CLICAR_BOTAO_NO_TEXTO, "gravar e fechar", "Gravar e Fechar"
        ) or ""
        logging.info("Gravar e Fechar: %s", resultado)
        if resultado != "clicou":
            raise ErroLocalizacaoIds("Não foi possível clicar em Gravar e Fechar.")
        limite = time() + 20
        while time() < limite:
            self._aguardar_carregamento()
            dialogo = self.sessao.navegador.execute_script(JS_TEXTO_CAIXA) or ""
            if dialogo:
                return dialogo
            if not self.sessao.navegador.execute_script(JS_LER_JANELA):
                return ""
            sleep(0.4)
        raise ErroLocalizacaoIds("O popup continuou aberto depois de Gravar e Fechar.")

    def _clicar_na_caixa(self, contem, botao):
        resultado = self.sessao.navegador.execute_script(
            JS_CLICAR_BOTAO_NO_TEXTO, contem, botao
        ) or ""
        logging.info("Clique em %s: %s", botao, resultado)
        if resultado != "clicou":
            raise ErroLocalizacaoIds(f"O botão {botao} não foi clicado.")
        self._aguardar_carregamento()

    def _esperar_caixa(self, segundos, contem):
        limite = time() + segundos
        while time() < limite:
            texto = self.sessao.navegador.execute_script(JS_TEXTO_CAIXA) or ""
            if contem.casefold() in texto.casefold():
                logging.info("Caixa: %s", texto[:180])
                return texto
            sleep(0.4)
        return ""

    def _abrir_linha_grade(self, texto):
        linha = self.sessao.navegador.execute_script(
            """
            const texto = String(arguments[0] || '').toLowerCase();
            function limpar(el) {
              return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
            }
            const linhas = [...document.querySelectorAll('table.x-grid-item')];
            return linhas.find((item) => {
              const caixa = item.getBoundingClientRect();
              return caixa.width > 0 && caixa.height > 0
                && limpar(item).toLowerCase().indexOf(texto) !== -1;
            }) || null;
            """,
            texto,
        )
        if linha is None:
            return False
        ActionChains(self.sessao.navegador).double_click(linha).perform()
        try:
            self._aguardar_janela()
        except ErroLocalizacaoIds:
            return False
        logging.info("Linha do encaminhamento reaberta")
        return True

    def _focar_texto(self, texto, segundos):
        navegador = self.sessao.navegador
        limite = time() + segundos
        titulos = set()
        while time() < limite:
            for handle in list(navegador.window_handles):
                navegador.switch_to.window(handle)
                navegador.switch_to.default_content()
                titulo = navegador.title or ""
                if titulo not in titulos:
                    logging.info("Janela aberta: %s", titulo)
                    titulos.add(titulo)
                if self._entrar_onde_tem(texto):
                    logging.info("Tela com %s na janela %s", texto, titulo)
                    return True
            sleep(0.5)
        return False

    def _entrar_onde_tem(self, texto):
        navegador = self.sessao.navegador
        navegador.switch_to.default_content()
        if self._achou_texto(texto):
            return True
        frames = navegador.find_elements(By.CSS_SELECTOR, "iframe, frame")
        for indice, frame in enumerate(frames):
            navegador.switch_to.default_content()
            try:
                navegador.switch_to.frame(frame)
            except Exception:
                continue
            if self._achou_texto(texto):
                logging.info("Conteúdo encontrado no iframe %s", indice)
                return True
            for subindice, sub in enumerate(navegador.find_elements(By.CSS_SELECTOR, "iframe, frame")):
                try:
                    navegador.switch_to.frame(sub)
                except Exception:
                    continue
                if self._achou_texto(texto):
                    logging.info("Conteúdo encontrado no iframe %s.%s", indice, subindice)
                    return True
                navegador.switch_to.parent_frame()
        navegador.switch_to.default_content()
        return False

    def _achou_texto(self, texto):
        if not self._pagina_contem(texto):
            return False
        self._ativar_aba_regulacao()
        return self._pagina_contem(texto)

    def _rolar_painel(self):
        self.sessao.navegador.execute_script(
            """
            const alvos = [...document.querySelectorAll('.x-panel-body, .x-box-inner, .x-scroller')];
            for (const el of alvos) {
              if (el.scrollHeight > el.clientHeight + 20) el.scrollTop = el.scrollHeight;
            }
            window.scrollTo(0, document.body.scrollHeight || 0);
            """
        )

    def _logar_botoes(self):
        botoes = self.sessao.navegador.execute_script(
            """
            function limpar(el) {
              return (el.innerText || el.getAttribute('data-qtip') || el.getAttribute('title') || '')
                .replace(/\\s+/g, ' ').trim();
            }
            function visivel(el) {
              const caixa = el.getBoundingClientRect();
              return caixa.width > 0 && caixa.height > 0;
            }
            return [...new Set(
              [...document.querySelectorAll('.x-btn, button')].filter(visivel).map(limpar).filter(
                (texto) => texto && texto.length < 40 && !/\\d{5,}/.test(texto)
              )
            )].slice(0, 30);
            """
        ) or []
        logging.info("Botões da regulação: %s", " | ".join(botoes) or "nenhum")

    def _ativar_aba_regulacao(self):
        abas = self.sessao.navegador.execute_script(JS_LISTAR_ABAS) or []
        for aba in abas:
            baixo = aba.casefold()
            if "solicita" in baixo or "regula" in baixo:
                self._clicar({"contem": aba[:40]})
                self._aguardar_carregamento()
                logging.info("Aba de regulação: %s", aba)
                return

    def _voltar_atendimento(self, nome_paciente):
        navegador = self.sessao.navegador
        navegador.switch_to.default_content()
        if self._janela_atendimento in navegador.window_handles:
            navegador.switch_to.window(self._janela_atendimento)
        self._abrir_aba_paciente(nome_paciente)
        self._abrir_aba(ABA_ENCAMINHAMENTOS, contem="Encaminham")
        self._ler_encaminhamentos()

    def _rolar(self, campo):
        self.sessao.navegador.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});",
            campo,
        )

    def _pagina_contem(self, texto):
        return bool(self.sessao.navegador.execute_script(JS_PAGINA_CONTEM, texto))

    def _celula_contem(self, texto):
        return bool(
            self.sessao.navegador.execute_script(
                """
                const texto = String(arguments[0] || '').toLowerCase();
                function limpar(el) {
                  return (el.innerText || el.textContent || '').replace(/\\s+/g, ' ').trim();
                }
                return [...document.querySelectorAll('td')].some((celula) => {
                  const caixa = celula.getBoundingClientRect();
                  return caixa.width > 0 && caixa.height > 0
                    && limpar(celula).toLowerCase().indexOf(texto) !== -1;
                });
                """,
                texto,
            )
        )

    def _tem_cardiologia(self):
        grade = self.sessao.navegador.execute_script(JS_GRADE_ENCAMINHAMENTOS) or {}
        for linha in grade.get("linhas") or []:
            if any(parte.strip() == "18" or "CARDIOLOGISTA" in parte.upper() for parte in linha):
                return True
        return False

    def _grade_contem(self, texto):
        grade = self.sessao.navegador.execute_script(JS_GRADE_ENCAMINHAMENTOS) or {}
        linhas = grade.get("linhas") or []
        alvo = texto.casefold()
        return any(alvo in " ".join(linha).casefold() for linha in linhas)

    def _abrir_aba_paciente(self, nome_paciente):
        logging.info("Abrindo a aba do atendimento de %s", nome_paciente)
        limite = time() + 20
        while time() < limite:
            abas = self.sessao.navegador.execute_script(JS_LISTAR_ABAS) or []
            if ABA_DADOS_CLINICOS in abas and ABA_SAIDA in abas:
                logging.info("Atendimento aberto. Aba interna %s já está visível.", ABA_DADOS_CLINICOS)
                return
            titulo = self.sessao.navegador.execute_script(JS_CLICAR_ABA_PACIENTE, nome_paciente)
            if titulo:
                logging.info(
                    "Aba do paciente clicada (%s): %s",
                    titulo.get("classe") or titulo.get("tag"),
                    titulo.get("valor"),
                )
                self._aguardar_carregamento()
                return
            sleep(0.4)
        abas = self.sessao.navegador.execute_script(JS_LISTAR_ABAS) or []
        logging.info("Abas visíveis: %s", " || ".join(abas))
        raise ErroLocalizacaoIds(
            f"A aba do atendimento de {nome_paciente} não apareceu depois do duplo clique."
        )

    def _abrir_aba(self, rotulo, contem=None):
        logging.info("Abrindo a aba %s", rotulo)
        titulo = self._clicar({"texto": rotulo})
        criterio = {"texto": rotulo}
        if not titulo and contem:
            titulo = self._clicar({"contem": contem})
            criterio = {"contem": contem}
        if not titulo:
            raise ErroLocalizacaoIds(f"A aba {rotulo} não está visível no atendimento.")
        self._aguardar_ativa(criterio)
        logging.info("Aba ativa: %s", titulo)
        self._pausar_tela(titulo)

    def _pausar_tela(self, nome):
        logging.info("Pausa de %s segundos em %s", PAUSA_TELA, nome)
        sleep(PAUSA_TELA)

    def _clicar(self, criterio):
        return self.sessao.navegador.execute_script(JS_CLICAR_ABA, criterio) or ""

    def _aguardar_ativa(self, criterio):
        navegador = self.sessao.navegador
        limite = time() + 5
        while time() < limite and not self._esta_carregando() and not self._aba_ativa(criterio):
            sleep(0.2)
        self._aguardar_carregamento()
        if not self._aba_ativa(criterio):
            raise ErroLocalizacaoIds("A aba clicada não ficou ativa.")

    def _aguardar_carregamento(self):
        WebDriverWait(self.sessao.navegador, TEMPO_ESPERA).until(
            lambda _navegador: not self._esta_carregando()
        )

    def _aba_ativa(self, criterio):
        try:
            return bool(self.sessao.navegador.execute_script(JS_ABA_ATIVA, criterio))
        except Exception:
            return False

    def _esta_carregando(self):
        try:
            return bool(self.sessao.navegador.execute_script(JS_CARREGANDO))
        except Exception:
            return False

    def _confirmar_dados_clinicos(self):
        encontrados = self.sessao.navegador.execute_script(
            JS_ROTULOS_VISIVEIS, list(ROTULOS_DADOS_CLINICOS)
        ) or []
        logging.info("Rótulos visíveis em Dados Clínicos: %s", ", ".join(encontrados) or "nenhum")
        if "Anamnese e HDA" not in encontrados:
            raise ErroLocalizacaoIds("A área Anamnese e HDA não apareceu em Dados Clínicos.")

    def _abrir_incluir(self, titulo_painel):
        logging.info("Abrindo Incluir de %s, sem gravar", titulo_painel)
        abriu = self.sessao.navegador.execute_script(JS_CLICAR_INCLUIR_PAINEL, titulo_painel)
        if not abriu:
            raise ErroLocalizacaoIds(f"O Incluir de {titulo_painel} não foi encontrado.")
        janela = self._aguardar_janela()
        logging.info("Janela: %s", janela.get("titulo") or titulo_painel)
        return janela

    def _preencher_cid(self, cid_tasy):
        codigo = _codigo_cid(cid_tasy) or CID_PADRAO_IDS
        if codigo != CID_PADRAO_IDS and self._escolher_combo("CID", codigo):
            logging.info("CID do Tasy selecionado: %s", codigo)
            return
        if codigo != CID_PADRAO_IDS:
            logging.info("CID %s não apareceu na lista. Usando %s", codigo, CID_PADRAO_TEXTO)
        if not self._escolher_combo("CID", CID_PADRAO_IDS):
            raise ErroLocalizacaoIds(f"Não foi possível selecionar o CID padrão {CID_PADRAO_TEXTO}.")
        logging.info("CID padrão selecionado: %s", CID_PADRAO_TEXTO)

    def _preencher_especialidade(self):
        if not self._escolher_combo("Especialidade", "18", ESPECIALIDADE_CARDIOLOGIA_IDS):
            raise ErroLocalizacaoIds(
                f"Não foi possível selecionar a especialidade {ESPECIALIDADE_CARDIOLOGIA_IDS}."
            )
        logging.info("Especialidade selecionada: %s", ESPECIALIDADE_CARDIOLOGIA_IDS)

    def _preencher_conduta(self, exames):
        texto = (exames or "").strip()
        if not texto:
            logging.info("Conduta Adot. sem exames do Tasy nesta execução")
            return
        campo = self._campo_popup("Conduta Adot.")
        campo.click()
        campo.send_keys(Keys.CONTROL, "a")
        campo.send_keys(Keys.DELETE)
        campo.send_keys(texto)
        logging.info("Exames colocados em Conduta Adot.")

    def _campo_popup(self, rotulo):
        campo = WebDriverWait(self.sessao.navegador, TEMPO_ESPERA).until(
            lambda navegador: navegador.execute_script(JS_CAMPO_POPUP, rotulo)
        )
        if campo is None:
            raise ErroLocalizacaoIds(f"O campo {rotulo} não apareceu no popup.")
        return campo

    def _opcao_visivel(self, navegador, texto):
        alvo = texto.casefold()
        for item in navegador.find_elements(By.CSS_SELECTOR, ".x-boundlist-item"):
            try:
                if not item.is_displayed():
                    continue
                valor = (item.text or "").strip()
            except Exception:
                continue
            if alvo in valor.casefold():
                return item
        return None

    def _aguardar_janela(self):
        navegador = self.sessao.navegador
        try:
            return WebDriverWait(navegador, TEMPO_ESPERA).until(
                lambda _navegador: navegador.execute_script(JS_LER_JANELA)
            )
        except Exception as erro:
            raise ErroLocalizacaoIds("O popup do Incluir não abriu.") from erro

    def _fechar_sem_gravar(self):
        navegador = self.sessao.navegador
        for _ in range(3):
            resultado = navegador.execute_script(JS_FECHAR_JANELA)
            logging.info("Fechamento do popup: %s", resultado)
            if resultado == "sem-janela":
                return
            sleep(0.6)
            if not navegador.execute_script(JS_LER_JANELA):
                logging.info("Popup fechado sem gravar")
                return
        raise ErroLocalizacaoIds("O popup continuou aberto. Nada foi gravado.")

    def _ler_encaminhamentos(self):
        grade = self.sessao.navegador.execute_script(JS_GRADE_ENCAMINHAMENTOS)
        if not grade:
            raise ErroLocalizacaoIds("A grade de Encaminhamentos não apareceu.")
        cabecalhos = grade.get("cabecalhos") or []
        logging.info("Colunas do encaminhamento: %s", " | ".join(cabecalhos))
        faltantes = [coluna for coluna in COLUNAS_ENCAMINHAMENTO if coluna not in cabecalhos]
        if faltantes:
            logging.info("Colunas ainda não localizadas: %s", ", ".join(faltantes))
        linhas = grade.get("linhas") or []
        logging.info("Encaminhamentos já existentes na tela: %s", len(linhas))
        for linha in linhas:
            logging.info("Linha de encaminhamento: %s", " | ".join(linha))

    def _salvar(self, nome_arquivo):
        caminho = os.path.join(self.diretorio_logs, nome_arquivo)
        self.sessao.salvar_tela(caminho)


def _compactar(texto):
    return " ".join((texto or "").upper().split())


def _marca(texto):
    for linha in (texto or "").splitlines():
        limpa = " ".join(linha.split()).strip()
        if limpa:
            return limpa.upper()[:30]
    return ""


def _codigo_cid(cid):
    texto = (cid or "").strip().upper()
    if not texto:
        return ""
    return texto.split("-", 1)[0].split()[0].strip()
