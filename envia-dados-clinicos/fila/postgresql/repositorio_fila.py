import json
import logging
from pathlib import Path

from psycopg2.extras import Json

from configuracao.carregador_credenciais import CarregadorCredenciais
from dominio.evolucao import evolucao_da_fila
from dominio.status import (
    ERRO,
    EXAMES,
    EXAMES_GRAVADOS,
    EXTRAIDO,
    FINALIZADO,
    GRAVADO_IDS,
    GRAVANDO,
    GRAVANDO_EXAMES,
)
from fila.postgresql.conector_postgre import ConectorPostgre
from fila.postgresql.executor_postgre import ExecutorPostgre
from fila.postgresql.excecoes import ErroGerenciadorPostgre
from fila.postgresql.queries import (
    DELETE_LOGS_ANTIGOS,
    INSERT_EVOLUCAO,
    INSERT_LOG,
    SELECT_FILA_PORTAL,
    SELECT_LOGS_PORTAL,
    SELECT_MEDICO,
    SELECT_MEDICOS,
    SELECT_MEDICOS_DA_FILA,
    SELECT_MEDICOS_PORTAL,
    SELECT_PENDENTES,
    SELECT_POR_CHAVE,
    SELECT_RESUMO_FILA,
    UPDATE_MEDICO_ATIVO,
    UPDATE_PAYLOAD,
    UPDATE_STATUS,
    UPSERT_MEDICO,
)

CHAVES_POSTGRESQL = ("usuario", "senha", "host", "port", "dbname")
CAMINHO_ESQUEMA = Path(__file__).with_name("esquema_dados_clinicos.sql")
STATUS_PRESERVADOS = (
    GRAVANDO,
    GRAVADO_IDS,
    EXAMES,
    GRAVANDO_EXAMES,
    EXAMES_GRAVADOS,
    FINALIZADO,
)


class RepositorioFila:
    def __init__(self, diretorio_credenciais):
        carregador = CarregadorCredenciais(diretorio_credenciais)
        self._config = carregador.obter("postgresql", CHAVES_POSTGRESQL)
        self._conector = ConectorPostgre(self._config)

    def garantir_estrutura(self):
        self._conector.conectar(
            f"PostgreSQL: conferindo a fila em {self._config['dbname']}."
        )
        try:
            executor = ExecutorPostgre(self._conector)
            for sentenca in _ler_sentencas(CAMINHO_ESQUEMA):
                executor.executar(sentenca)
            self._conector.commit()
            logging.info("Tabelas da fila, dos médicos e dos logs conferidas.")
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def registrar(self, evolucao):
        if not evolucao.nome:
            raise ErroGerenciadorPostgre("Evolução sem nome do paciente.")

        self._conector.conectar("PostgreSQL: gravando evolução na fila.")
        try:
            executor = ExecutorPostgre(self._conector)
            if evolucao.chave_origem and self._ja_avancou(executor, evolucao.chave_origem):
                return "mantida"
            if evolucao.chave_origem and self._atualizar(executor, evolucao):
                self._conector.commit()
                logging.info("Evolução atualizada na fila: %s", evolucao.nome)
                return "atualizada"
            executor.executar(INSERT_EVOLUCAO, self._parametros(evolucao))
            self._conector.commit()
            logging.info("Evolução inserida na fila: %s", evolucao.nome)
            return "inserida"
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def listar_para_ids(self):
        self._conector.conectar("PostgreSQL: lendo a fila para o IDS.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(
                SELECT_PENDENTES,
                ([EXTRAIDO, ERRO],),
            )
            return [_registro_fila(linha) for linha in linhas]
        finally:
            self._conector.desconectar()

    def listar_para_exames(self):
        self._conector.conectar("PostgreSQL: lendo a fila da fase de exames.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(
                SELECT_PENDENTES,
                ([EXAMES, GRAVANDO_EXAMES],),
            )
            return [_registro_fila(linha) for linha in linhas]
        finally:
            self._conector.desconectar()

    def listar_medicos(self):
        self._conector.conectar("PostgreSQL: lendo o cadastro de médicos.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(SELECT_MEDICOS)
            return [_medico(linha) for linha in linhas]
        finally:
            self._conector.desconectar()

    def listar_medicos_portal(self):
        self._conector.conectar("PostgreSQL: lendo o cadastro de médicos para o portal.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(SELECT_MEDICOS_PORTAL)
            return [_medico_portal(linha) for linha in linhas]
        finally:
            self._conector.desconectar()

    def obter_medico(self, cd_medico):
        self._conector.conectar("PostgreSQL: lendo um médico do cadastro.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(
                SELECT_MEDICO,
                (str(cd_medico).strip(),),
            )
            if not linhas:
                return None
            return _medico(linhas[0])
        finally:
            self._conector.desconectar()

    def codigos_medicos_ativos(self):
        return [
            medico["cd_medico"]
            for medico in self.listar_medicos()
            if medico.get("ie_ativo")
            and medico.get("usuario_ids")
            and medico.get("senha_ids")
        ]

    def salvar_medico(self, medico):
        codigo = str(medico.get("cd_medico") or "").strip()
        nome = str(medico.get("nm_medico") or "").strip()
        usuario = str(medico.get("usuario_ids") or "").strip()
        senha = medico.get("senha_ids")
        if not codigo or not nome or not usuario:
            raise ErroGerenciadorPostgre(
                "Informe o código do Tasy, o nome e o usuário do IDS."
            )
        existente = self.obter_medico(codigo)
        if senha in (None, ""):
            if not existente or not existente.get("senha_ids"):
                raise ErroGerenciadorPostgre("Informe a senha do IDS deste médico.")
            senha = existente["senha_ids"]
        ordem = medico.get("nr_ordem")
        try:
            ordem = int(ordem)
        except (TypeError, ValueError):
            ordem = 0
        ativo = bool(medico.get("ie_ativo"))
        self._conector.conectar("PostgreSQL: gravando o cadastro do médico.")
        try:
            ExecutorPostgre(self._conector).executar(
                UPSERT_MEDICO,
                (codigo, nome, usuario, senha, ordem, ativo),
            )
            self._conector.commit()
            logging.info("Médico %s gravado no cadastro de acesso ao IDS.", codigo)
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def definir_medico_ativo(self, cd_medico, ativo):
        self._conector.conectar("PostgreSQL: atualizando a situação do médico.")
        try:
            quantidade = ExecutorPostgre(self._conector).executar(
                UPDATE_MEDICO_ATIVO,
                (bool(ativo), str(cd_medico).strip()),
            )
            self._conector.commit()
            return quantidade
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def listar_fila_portal(self, filtros=None):
        consulta, parametros = _consulta_fila_portal(filtros or {})
        self._conector.conectar("PostgreSQL: lendo a fila para o portal.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(
                consulta,
                parametros,
            )
            return [_item_portal(linha) for linha in linhas]
        finally:
            self._conector.desconectar()

    def resumir_fila(self):
        self._conector.conectar("PostgreSQL: resumindo a fila.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(SELECT_RESUMO_FILA)
            resumo = {status: 0 for status in (
                "extraido",
                "pronto",
                "gravando",
                "gravado_ids",
                "exames",
                "gravando_exames",
                "exames_gravados",
                "finalizado",
                "erro",
            )}
            total = 0
            for status, quantidade in linhas:
                resumo[status] = quantidade
                total += quantidade
            resumo["total"] = total
            return resumo
        finally:
            self._conector.desconectar()

    def listar_medicos_da_fila(self):
        self._conector.conectar("PostgreSQL: lendo os médicos da fila.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(SELECT_MEDICOS_DA_FILA)
            return [
                {
                    "cd_medico": str(linha[0]).strip(),
                    "nm_medico": (linha[1] or "").strip(),
                }
                for linha in linhas
            ]
        finally:
            self._conector.desconectar()

    def listar_logs_portal(self, filtros=None):
        consulta, parametros = _consulta_logs_portal(filtros or {})
        self._conector.conectar("PostgreSQL: lendo os logs para o portal.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(
                consulta,
                parametros,
            )
            return [_log_portal(linha) for linha in linhas]
        finally:
            self._conector.desconectar()

    def registrar_log(self, registro):
        self.garantir_estrutura()
        self._conector.conectar("PostgreSQL: registrando a execução.")
        try:
            ExecutorPostgre(self._conector).executar(
                INSERT_LOG,
                (
                    registro["cd_processo"],
                    registro["comando"],
                    registro["versao"],
                    registro["inicio"],
                    registro["fim"],
                    registro["duracao"],
                    registro["status"],
                    registro["arquivo"],
                    (registro.get("erro") or "")[:2000] or None,
                ),
            )
            self._conector.commit()
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def apagar_logs_anteriores(self, limite):
        self._conector.conectar("PostgreSQL: apagando logs antigos.")
        try:
            quantidade = ExecutorPostgre(self._conector).executar(
                DELETE_LOGS_ANTIGOS,
                (limite,),
            )
            self._conector.commit()
            return quantidade
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def marcar(self, item_id, status, erro=None):
        self._conector.conectar("PostgreSQL: atualizando status da fila.")
        try:
            ExecutorPostgre(self._conector).executar(
                UPDATE_STATUS,
                (status, erro, item_id),
            )
            self._conector.commit()
            logging.info("Fila %s atualizada para %s.", item_id, status)
        except Exception:
            self._conector.rollback()
            raise
        finally:
            self._conector.desconectar()

    def _ja_avancou(self, executor, chave_origem):
        existente = executor.executar_select(SELECT_POR_CHAVE, (chave_origem,))
        if not existente:
            return False
        status = existente[0][1]
        if status not in STATUS_PRESERVADOS:
            return False
        logging.info(
            "Evolução %s mantida com status %s.",
            chave_origem,
            status,
        )
        return True

    def _atualizar(self, executor, evolucao):
        existente = executor.executar_select(SELECT_POR_CHAVE, (evolucao.chave_origem,))
        if not existente:
            return False
        executor.executar(
            UPDATE_PAYLOAD,
            (
                evolucao.nome,
                evolucao.data_nascimento,
                evolucao.data_atendimento,
                Json(evolucao.para_payload()),
                EXTRAIDO,
                evolucao.cd_medico,
                evolucao.nm_medico,
                evolucao.chave_origem,
            ),
        )
        return True

    def _parametros(self, evolucao):
        return (
            evolucao.chave_origem,
            evolucao.nome,
            evolucao.data_nascimento,
            evolucao.data_atendimento,
            Json(evolucao.para_payload()),
            EXTRAIDO,
            evolucao.cd_medico,
            evolucao.nm_medico,
        )


def _ler_sentencas(caminho):
    bloco = []
    sentencas = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        if linha.strip().startswith("--"):
            continue
        bloco.append(linha)
        if linha.rstrip().endswith(";"):
            sentenca = "\n".join(bloco).strip()
            if sentenca:
                sentencas.append(sentenca)
            bloco = []
    return sentencas


def _registro_fila(linha):
    payload = linha[5]
    if isinstance(payload, str):
        payload = json.loads(payload)
    evolucao = evolucao_da_fila(
        {
            "nm_paciente": linha[2],
            "dt_nascimento": linha[3],
            "dt_atendimento": linha[4],
            "cd_chave_origem": linha[1],
            "payload": payload or {},
        }
    )
    if linha[6]:
        evolucao.cd_medico = str(linha[6]).strip()
    if linha[7]:
        evolucao.nm_medico = str(linha[7]).strip()
    return {"id": linha[0], "evolucao": evolucao}


def _medico(linha):
    return {
        "cd_medico": str(linha[0]).strip(),
        "nm_medico": (linha[1] or "").strip(),
        "usuario_ids": (linha[2] or "").strip(),
        "senha_ids": linha[3] or "",
        "nr_ordem": 0 if linha[4] is None else linha[4],
        "ie_ativo": bool(linha[5]),
    }


def _medico_portal(linha):
    return {
        "cd_medico": str(linha[0]).strip(),
        "nm_medico": (linha[1] or "").strip(),
        "usuario_ids": (linha[2] or "").strip(),
        "nr_ordem": 0 if linha[3] is None else linha[3],
        "ie_ativo": bool(linha[4]),
        "dt_atualizacao": linha[5],
    }


def _item_portal(linha):
    payload = linha[11]
    if isinstance(payload, str):
        payload = json.loads(payload)
    payload = payload or {}
    status = linha[5] or ""
    atualizado = linha[10]
    return {
        "id": linha[0],
        "atendimento": linha[1] or "",
        "paciente": linha[2] or "",
        "nascimento": linha[3],
        "data": linha[4],
        "status": status,
        "erro": linha[6] or "",
        "cd_medico": linha[7] or "",
        "medico": linha[8] or "",
        "extraido": linha[9],
        "atualizado": atualizado,
        "integrado": atualizado if status in (
            "gravado_ids",
            "exames",
            "gravando_exames",
            "exames_gravados",
            "finalizado",
        ) else None,
        "conduta": payload.get("conduta") or "",
        "prescricoes": payload.get("prescricoes") or [],
        "encaminhamentos": payload.get("encaminhamentos") or [],
        "exames": payload.get("exames") or [],
    }


def _log_portal(linha):
    return {
        "id": linha[0],
        "processo": linha[1] or "",
        "comando": linha[2] or "",
        "versao": linha[3] or "",
        "inicio": linha[4],
        "fim": linha[5],
        "duracao": linha[6],
        "status": linha[7] or "",
        "arquivo": linha[8] or "",
        "erro": linha[9] or "",
    }


def _consulta_fila_portal(filtros):
    clausulas = []
    parametros = []
    busca = (filtros.get("busca") or "").strip()
    if busca:
        clausulas.append(
            "(nm_paciente ILIKE %s OR COALESCE(cd_chave_origem, '') ILIKE %s)"
        )
        parametros.extend([f"%{busca}%", f"%{busca}%"])
    status = (filtros.get("status") or "").strip()
    if status:
        clausulas.append("ie_status = %s")
        parametros.append(status)
    medico = (filtros.get("medico") or "").strip()
    if medico == "sem":
        clausulas.append("(cd_medico IS NULL OR cd_medico = '')")
    elif medico:
        clausulas.append("cd_medico = %s")
        parametros.append(medico)
    if filtros.get("data_de"):
        clausulas.append("dt_atendimento >= %s")
        parametros.append(filtros["data_de"])
    if filtros.get("data_ate"):
        clausulas.append("dt_atendimento <= %s")
        parametros.append(filtros["data_ate"])
    if filtros.get("integrado_de"):
        clausulas.append("dt_atualizacao >= %s")
        parametros.append(filtros["integrado_de"])
    if filtros.get("integrado_ate"):
        clausulas.append("dt_atualizacao < %s")
        parametros.append(filtros["integrado_ate"])
    consulta = SELECT_FILA_PORTAL
    if clausulas:
        consulta += " WHERE " + " AND ".join(clausulas)
    consulta += " ORDER BY dt_atualizacao DESC, id DESC LIMIT 500"
    return consulta, tuple(parametros)


def _consulta_logs_portal(filtros):
    clausulas = []
    parametros = []
    comando = (filtros.get("comando") or "").strip()
    if comando:
        clausulas.append("ds_comando = %s")
        parametros.append(comando)
    status = (filtros.get("status") or "").strip()
    if status:
        clausulas.append("ie_status = %s")
        parametros.append(status)
    if filtros.get("data_de"):
        clausulas.append("dt_inicio >= %s")
        parametros.append(filtros["data_de"])
    if filtros.get("data_ate"):
        clausulas.append("dt_inicio < %s")
        parametros.append(filtros["data_ate"])
    consulta = SELECT_LOGS_PORTAL
    if clausulas:
        consulta += " WHERE " + " AND ".join(clausulas)
    consulta += " ORDER BY dt_inicio DESC, id DESC LIMIT 200"
    return consulta, tuple(parametros)
