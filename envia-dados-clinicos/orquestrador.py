import logging
import os

from configuracao.carregador_credenciais import CarregadorCredenciais
from configuracao.excecoes import ErroConfigParser

SECOES = {
    "ids": ("url", "usuario", "senha"),
    "oracle": ("usuario", "senha", "host", "port", "service_name"),
    "postgresql": ("usuario", "senha", "host", "port", "dbname"),
    "gmail": ("email_remetente", "senha_remetente"),
    "portal": ("usuario", "senha"),
}


class Orquestrador:
    def __init__(self, diretorio_credenciais, diretorio_logs):
        self.diretorio_credenciais = diretorio_credenciais
        self.diretorio_logs = diretorio_logs
        self.linhas_relatorio = []

    def status(self):
        if not os.path.isfile(self.diretorio_credenciais):
            logging.error(
                'Crie credenciais.ini a partir de credenciais.exemplo.ini em "%s".',
                os.path.dirname(self.diretorio_credenciais),
            )
            return
        try:
            carregador = CarregadorCredenciais(self.diretorio_credenciais)
        except ErroConfigParser as erro:
            logging.error("%s", erro)
            return
        for secao, estado in carregador.diagnosticar(SECOES):
            logging.info("Seção [%s]: %s", secao, estado)
        logging.info("Busca no IDS isolada em ids/localizar_paciente.py.")
        logging.info("Critério atual da busca: nome e data de nascimento.")
        logging.info("Fila PostgreSQL exclusiva: dados_clinicos_tasy_ids.")
        logging.info("A gravação no IDS usa o usuário do médico cadastrado em medicos_ids.")
        logging.info("A extração do dia lê só os médicos ativos com acesso ao IDS.")
        logging.info("O ciclo de 10 minutos só extrai. A gravação do dia continua bloqueada.")
        logging.info("Os exames entram na extração e ficam para a fase exames, depois da gravação clínica.")

    def login(self):
        from ids.sessao import SessaoIds

        sessao = SessaoIds(self.diretorio_credenciais)
        try:
            sessao.iniciar_chrome()
            sessao.realizar_login()
            logging.info("Login conferido. Nenhuma gravação clínica nesta execução.")
        except Exception:
            self._salvar_falha(sessao)
            raise
        finally:
            sessao.encerrar_chrome()

    def preparar_fila(self):
        from fila.postgresql.repositorio_fila import RepositorioFila

        RepositorioFila(self.diretorio_credenciais).garantir_estrutura()

    def extrair(self):
        from extracao.oracle.extrator import ExtratorOracle
        from fila.postgresql.repositorio_fila import RepositorioFila
        from mapeamento.de_para import DeParaClinico

        self.linhas_relatorio = []
        repositorio = RepositorioFila(self.diretorio_credenciais)
        repositorio.garantir_estrutura()
        codigos = repositorio.codigos_medicos_ativos()
        if not codigos:
            logging.info(
                "Nenhum médico ativo com acesso ao IDS. A extração não leu o Tasy."
            )
            return []
        logging.info("Médicos ativos na extração: %s", len(codigos))
        evolucoes = ExtratorOracle(self.diretorio_credenciais).extrair(codigos)
        de_para = DeParaClinico()
        inseridas = atualizadas = mantidas = 0
        for evolucao in evolucoes:
            situacao = repositorio.registrar(de_para.traduzir(evolucao))
            self.linhas_relatorio.append(_linha_relatorio(evolucao, situacao))
            if situacao == "inserida":
                inseridas += 1
            elif situacao == "atualizada":
                atualizadas += 1
            elif situacao == "mantida":
                mantidas += 1
        logging.info(
            "Atendimentos lidos no Oracle: %s. Inseridos: %s. Atualizados: %s. Mantidos: %s.",
            len(evolucoes),
            inseridas,
            atualizadas,
            mantidas,
        )
        return evolucoes

    def integrar_paciente(self, identificador, data_atendimento=None):
        from datetime import datetime

        from extracao.oracle.extrator import ExtratorOracle
        from fila.postgresql.repositorio_fila import RepositorioFila
        from mapeamento.de_para import DeParaClinico

        if isinstance(data_atendimento, str):
            data_atendimento = datetime.strptime(data_atendimento, "%d/%m/%Y")
        identificador = (identificador or "").strip()
        if not identificador:
            raise ValueError("Informe o número do atendimento ou o nome do paciente.")

        self.linhas_relatorio = []
        encontrados = ExtratorOracle(self.diretorio_credenciais).extrair_paciente(
            identificador,
            data_atendimento,
        )
        if not encontrados:
            logging.error("Nenhum atendimento encontrado para '%s'.", identificador)
            return
        if len(encontrados) > 1:
            chaves = ", ".join(numero for numero, _evolucao in encontrados)
            logging.error(
                "Há %s atendimentos com esse nome. Informe o número: %s.",
                len(encontrados),
                chaves,
            )
            return
        numero, evolucao = encontrados[0]
        if not evolucao:
            logging.error(
                "O atendimento %s não tem nota, receita, encaminhamento ou exame liberado.",
                numero,
            )
            return

        evolucao = DeParaClinico().traduzir(evolucao)
        repositorio = RepositorioFila(self.diretorio_credenciais)
        repositorio.garantir_estrutura()
        situacao = repositorio.registrar(evolucao)
        if situacao == "mantida":
            logging.info(
                "Atendimento %s já foi integrado. A gravação no IDS não será repetida.",
                evolucao.chave_origem,
            )
            self.linhas_relatorio.append(_linha_relatorio(evolucao, situacao))
            return
        motivo = self._motivo_medico(repositorio, evolucao)
        if motivo:
            item = self._item_da_chave(repositorio, evolucao.chave_origem)
            if item:
                from dominio.status import ERRO

                repositorio.marcar(item["id"], ERRO, motivo)
            logging.error(
                "Atendimento %s não entra no IDS. %s",
                evolucao.chave_origem,
                motivo,
            )
            self.linhas_relatorio.append(_linha_relatorio(evolucao, "erro", motivo))
            return
        self.linhas_relatorio.append(_linha_relatorio(evolucao, situacao))
        logging.info("Integrando apenas o atendimento %s.", evolucao.chave_origem)
        self.consumir(chave=evolucao.chave_origem, permitir_gravacao=True)

    def localizar(self, nome=None):
        from datetime import date

        from ids.localizar_paciente import CriterioLocalizacao, LocalizadorPacienteIds
        from ids.sessao import SessaoIds

        sessao = SessaoIds(self.diretorio_credenciais)
        try:
            sessao.iniciar_chrome()
            sessao.realizar_login()
            localizador = LocalizadorPacienteIds(sessao)
            if nome:
                localizador.localizar(CriterioLocalizacao(nome, date.today()))
                logging.info("Paciente aberto na lista de hoje: %s", nome)
                self._salvar_tela(sessao, "abertura_ids.png")
                return
            nomes = localizador.listar_nomes(date.today())
            logging.info("Pacientes visíveis na data de hoje: %s", len(nomes))
            for encontrado in nomes:
                logging.info("Linha: %s", encontrado)
        except Exception:
            self._salvar_falha(sessao)
            raise
        finally:
            sessao.encerrar_chrome()

    def mapear(self, nome, data_atendimento=None):
        from datetime import date, datetime

        from ids.abas_atendimento import NavegadorAbasIds
        from ids.localizar_paciente import CriterioLocalizacao, LocalizadorPacienteIds
        from ids.sessao import SessaoIds

        if not nome:
            raise ValueError("Informe o nome do paciente para mapear as abas.")
        if isinstance(data_atendimento, str):
            data_atendimento = datetime.strptime(data_atendimento, "%d/%m/%Y").date()
        data_atendimento = data_atendimento or date.today()
        sessao = SessaoIds(self.diretorio_credenciais)
        try:
            sessao.iniciar_chrome()
            sessao.realizar_login()
            localizador = LocalizadorPacienteIds(sessao)
            localizador.localizar(CriterioLocalizacao(nome, data_atendimento))
            NavegadorAbasIds(sessao, self.diretorio_logs).percorrer(nome)
            logging.info("Abas percorridas sem preencher nem gravar: %s", nome)
        except Exception:
            self._salvar_falha(sessao)
            raise
        finally:
            sessao.encerrar_chrome()

    def consumir(self, chave=None, permitir_gravacao=False):
        from dominio.medicos import agrupar_por_medico, motivo_sem_acesso
        from dominio.status import ERRO, EXTRAIDO, GRAVADO_IDS, GRAVANDO
        from fila.postgresql.repositorio_fila import RepositorioFila
        from ids.excecoes import ErroLocalizacaoIds, ErroTelaIdsNaoMapeada

        if chave is None:
            self.linhas_relatorio = []
        repositorio = RepositorioFila(self.diretorio_credenciais)
        repositorio.garantir_estrutura()
        pendentes = repositorio.listar_para_ids()
        if chave is not None:
            pendentes = [
                item
                for item in pendentes
                if item["evolucao"].chave_origem == str(chave)
            ]
        logging.info("Itens da fila aguardando o IDS: %s", len(pendentes))
        if not pendentes:
            return

        medicos = {
            medico["cd_medico"]: medico for medico in repositorio.listar_medicos()
        }
        for grupo in agrupar_por_medico(pendentes, medicos):
            self._consumir_medico(
                repositorio,
                grupo,
                motivo_sem_acesso(grupo),
                ErroLocalizacaoIds,
                ErroTelaIdsNaoMapeada,
                ERRO,
                EXTRAIDO,
                GRAVADO_IDS,
                GRAVANDO,
                permitir_gravacao,
            )

    def _consumir_medico(
        self,
        repositorio,
        grupo,
        motivo,
        erro_localizacao,
        erro_tela,
        status_erro,
        status_extraido,
        status_gravado,
        status_gravando,
        permitir_gravacao=False,
    ):
        from ids.gravador_clinico import GravadorClinicoIds
        from ids.localizar_paciente import LocalizadorPacienteIds
        from ids.sessao import SessaoIds

        medico = grupo["medico"]
        nome = _nome_medico(medico, grupo["itens"][0]["evolucao"])
        if motivo:
            logging.error("Médico %s não será acessado no IDS. %s", nome, motivo)
            for item in grupo["itens"]:
                repositorio.marcar(item["id"], status_erro, motivo)
                self.linhas_relatorio.append(
                    _linha_relatorio(item["evolucao"], status_erro, motivo, medico)
                )
            return

        logging.info(
            "Iniciando o médico %s. Pacientes nesta sequência: %s.",
            nome,
            len(grupo["itens"]),
        )
        sessao = SessaoIds(
            self.diretorio_credenciais,
            usuario=medico["usuario_ids"],
            senha=medico["senha_ids"],
        )
        try:
            try:
                sessao.iniciar_chrome()
                sessao.realizar_login()
            except Exception as erro:
                logging.error("Falha ao entrar no IDS com o médico %s: %s", nome, erro)
                self._salvar_falha(sessao)
                falha_login = "Falha ao entrar no IDS com o usuário deste médico."
                for item in grupo["itens"]:
                    repositorio.marcar(item["id"], status_erro, falha_login)
                    self.linhas_relatorio.append(
                        _linha_relatorio(item["evolucao"], status_erro, falha_login, medico)
                    )
                return
            localizador = LocalizadorPacienteIds(sessao)
            gravador = GravadorClinicoIds(
                sessao,
                self.diretorio_logs,
                permitir_gravacao=permitir_gravacao,
            )
            for item in grupo["itens"]:
                self._consumir_item(
                    repositorio,
                    localizador,
                    gravador,
                    item,
                    medico,
                    erro_localizacao,
                    erro_tela,
                    status_erro,
                    status_extraido,
                    status_gravado,
                    status_gravando,
                )
        finally:
            sessao.encerrar_chrome()
            logging.info("Sequência do médico %s encerrada.", nome)

    def _consumir_item(
        self,
        repositorio,
        localizador,
        gravador,
        item,
        medico,
        erro_localizacao,
        erro_tela,
        status_erro,
        status_extraido,
        status_gravado,
        status_gravando,
    ):
        from ids.localizar_paciente import criterio_da_evolucao

        evolucao = item["evolucao"]
        repositorio.marcar(item["id"], status_gravando, None)
        try:
            localizador.localizar(criterio_da_evolucao(evolucao))
            gravador.gravar(evolucao)
        except erro_tela as erro:
            repositorio.marcar(item["id"], status_extraido, None)
            self.linhas_relatorio.append(
                _linha_relatorio(evolucao, status_extraido, str(erro), medico)
            )
            raise erro
        except erro_localizacao as erro:
            if "ainda não foi mapeada" in str(erro):
                repositorio.marcar(item["id"], status_extraido, None)
                self.linhas_relatorio.append(
                    _linha_relatorio(evolucao, status_extraido, str(erro), medico)
                )
                raise erro
            repositorio.marcar(item["id"], status_erro, str(erro))
            self.linhas_relatorio.append(
                _linha_relatorio(evolucao, status_erro, str(erro), medico)
            )
            logging.error(
                "Falha ao localizar atendimento %s: %s",
                evolucao.chave_origem,
                erro,
            )
            return
        except Exception as erro:
            repositorio.marcar(item["id"], status_erro, str(erro))
            self.linhas_relatorio.append(
                _linha_relatorio(evolucao, status_erro, str(erro), medico)
            )
            logging.error(
                "Falha ao gravar atendimento %s no IDS: %s",
                evolucao.chave_origem,
                erro,
            )
            return
        if evolucao.exames:
            from dominio.status import EXAMES

            repositorio.marcar(item["id"], EXAMES, None)
            self.linhas_relatorio.append(
                _linha_relatorio(evolucao, EXAMES, "", medico)
            )
            logging.info(
                "Atendimento %s gravado no IDS. Os exames ficam para a fase seguinte.",
                evolucao.chave_origem,
            )
            return
        repositorio.marcar(item["id"], status_gravado, None)
        self.linhas_relatorio.append(
            _linha_relatorio(evolucao, status_gravado, "", medico)
        )

    def cadastrar_exames(self):
        """Segunda fase: depois da gravação clínica, cadastra os exames em uma sessão só."""
        from dominio.status import EXAMES, GRAVANDO_EXAMES
        from fila.postgresql.repositorio_fila import RepositorioFila
        from ids.cadastro_exames import CadastroExamesIds
        from ids.sessao import SessaoIds

        self.linhas_relatorio = []
        repositorio = RepositorioFila(self.diretorio_credenciais)
        repositorio.garantir_estrutura()
        pendentes = repositorio.listar_para_exames()
        logging.info("Itens aguardando o cadastro de exames: %s", len(pendentes))
        if not pendentes:
            return

        sessao = SessaoIds(self.diretorio_credenciais)
        try:
            sessao.iniciar_chrome()
            sessao.realizar_login()
            cadastro = CadastroExamesIds(sessao)
            cadastro.abrir_modulo()
            for item in pendentes:
                evolucao = item["evolucao"]
                repositorio.marcar(item["id"], GRAVANDO_EXAMES, None)
                try:
                    cadastro.preparar(evolucao)
                except Exception as erro:
                    repositorio.marcar(item["id"], EXAMES, str(erro))
                    self.linhas_relatorio.append(
                        _linha_relatorio(evolucao, EXAMES, str(erro))
                    )
                    logging.error(
                        "Falha ao preparar exames do atendimento %s: %s",
                        evolucao.chave_origem,
                        erro,
                    )
                    continue
                motivo = (
                    "A fase de exames abriu o módulo uma vez para todos os pacientes. "
                    "O Gravar dessa tela ainda não é acionado."
                )
                repositorio.marcar(item["id"], EXAMES, motivo)
                self.linhas_relatorio.append(
                    _linha_relatorio(evolucao, EXAMES, motivo)
                )
        except Exception as erro:
            self._salvar_falha(sessao)
            for item in pendentes:
                repositorio.marcar(item["id"], EXAMES, str(erro))
            raise
        finally:
            sessao.encerrar_chrome()

    def semear_medicos(self, caminho_seed):
        import configparser

        from extracao.oracle.extrator import ExtratorOracle
        from fila.postgresql.repositorio_fila import RepositorioFila

        if not os.path.isfile(caminho_seed):
            raise FileNotFoundError(
                f'Arquivo de seed não encontrado: "{caminho_seed}". '
                "Use seed_medicos.exemplo.ini."
            )
        config = configparser.ConfigParser(interpolation=None)
        if not config.read(caminho_seed, encoding="utf-8"):
            raise ValueError(f'Não foi possível ler "{caminho_seed}".')

        repositorio = RepositorioFila(self.diretorio_credenciais)
        repositorio.garantir_estrutura()
        extrator = ExtratorOracle(self.diretorio_credenciais)
        gravados = 0
        for secao in config.sections():
            nome = config.get(secao, "nome", fallback="").strip()
            usuario = config.get(secao, "usuario_ids", fallback="").strip()
            senha = config.get(secao, "senha_ids", fallback="")
            codigo = config.get(secao, "cd_medico", fallback="").strip()
            ordem = config.get(secao, "nr_ordem", fallback="1").strip() or "1"
            ativo = config.get(secao, "ie_ativo", fallback="true").strip().lower()
            if not nome or not usuario or not senha:
                raise ValueError(
                    f"A seção [{secao}] precisa de nome, usuario_ids e senha_ids."
                )
            if not codigo:
                encontrados = extrator.localizar_medico(nome)
                if not encontrados:
                    raise ValueError(
                        f'Nenhum médico no Tasy com o nome "{nome}".'
                    )
                if len(encontrados) > 1:
                    codigos = ", ".join(
                        str(item["cd_pessoa_fisica"]) for item in encontrados
                    )
                    raise ValueError(
                        f'Há mais de um médico com o nome "{nome}": {codigos}.'
                    )
                codigo = str(encontrados[0]["cd_pessoa_fisica"]).strip()
                nome_tasy = str(encontrados[0]["nm_pessoa_fisica"] or "").strip()
                if nome_tasy:
                    nome = nome_tasy
            repositorio.salvar_medico(
                {
                    "cd_medico": codigo,
                    "nm_medico": nome,
                    "usuario_ids": usuario,
                    "senha_ids": senha,
                    "nr_ordem": ordem,
                    "ie_ativo": ativo in ("1", "true", "sim", "s", "yes"),
                }
            )
            gravados += 1
            logging.info("Seed gravou o médico %s, código %s.", nome, codigo)
        logging.info("Médicos gravados pelo seed: %s", gravados)
        return gravados

    def _motivo_medico(self, repositorio, evolucao):
        from dominio.medicos import motivo_sem_acesso

        medicos = {
            medico["cd_medico"]: medico for medico in repositorio.listar_medicos()
        }
        codigo = evolucao.cd_medico or ""
        return motivo_sem_acesso(
            {
                "cd_medico": codigo,
                "medico": medicos.get(codigo),
            }
        )

    def _item_da_chave(self, repositorio, chave):
        for item in repositorio.listar_para_ids():
            if item["evolucao"].chave_origem == str(chave):
                return item
        return None

    def _salvar_falha(self, sessao):
        self._salvar_tela(sessao, "falha_ids.png")

    def _salvar_tela(self, sessao, nome_arquivo):
        caminho = os.path.join(self.diretorio_logs, nome_arquivo)
        try:
            sessao.salvar_tela(caminho)
            logging.info("Tela salva em %s", caminho)
        except Exception as erro:
            logging.error("Não foi possível salvar a tela do IDS: %s", erro)


def _linha_relatorio(evolucao, resultado, detalhe="", medico=None):
    return {
        "medico": _nome_medico(medico, evolucao),
        "paciente": evolucao.nome,
        "atendimento": evolucao.chave_origem or "",
        "data": evolucao.data_atendimento,
        "resultado": resultado,
        "detalhe": detalhe or "",
    }


def _nome_medico(medico, evolucao):
    if medico and medico.get("nm_medico"):
        return medico["nm_medico"]
    if evolucao.nm_medico:
        return evolucao.nm_medico
    if evolucao.cd_medico:
        return evolucao.cd_medico
    return "Sem médico"
