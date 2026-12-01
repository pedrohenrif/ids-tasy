import json
import logging
from pathlib import Path

from psycopg2.extras import Json

from configuracao.carregador_credenciais import CarregadorCredenciais
from dominio.evolucao import evolucao_da_fila
from dominio.status import ERRO, EXTRAIDO, FINALIZADO, GRAVADO_IDS, GRAVANDO
from fila.postgresql.conector_postgre import ConectorPostgre
from fila.postgresql.executor_postgre import ExecutorPostgre
from fila.postgresql.excecoes import ErroGerenciadorPostgre
from fila.postgresql.queries import (
    DELETE_LOGS_ANTIGOS,
    INSERT_EVOLUCAO,
    INSERT_LOG,
    SELECT_MEDICOS,
    SELECT_PENDENTES,
    SELECT_POR_CHAVE,
    UPDATE_PAYLOAD,
    UPDATE_STATUS,
)

CHAVES_POSTGRESQL = ("usuario", "senha", "host", "port", "dbname")
CAMINHO_ESQUEMA = Path(__file__).with_name("esquema_dados_clinicos.sql")
STATUS_PRESERVADOS = (GRAVANDO, GRAVADO_IDS, FINALIZADO)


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

    def listar_medicos(self):
        self._conector.conectar("PostgreSQL: lendo o cadastro de médicos.")
        try:
            linhas = ExecutorPostgre(self._conector).executar_select(SELECT_MEDICOS)
            return [_medico(linha) for linha in linhas]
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
