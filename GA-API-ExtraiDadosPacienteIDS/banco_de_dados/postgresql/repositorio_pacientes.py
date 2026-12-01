import logging
from pathlib import Path

from configuracao.carregador_credenciais import CarregadorCredenciais
from banco_de_dados.postgresql.conector_postgre import ConectorPostgre
from banco_de_dados.postgresql.executor_postgre import ExecutorPostgre
from banco_de_dados.postgresql.queries.insert_queries import INSERT_PACIENTE
from banco_de_dados.postgresql.queries.select_queries import SELECT_PACIENTE_EXISTE
from banco_de_dados.postgresql.queries.update_queries import UPDATE_DATA_HORA_PACIENTE

CHAVES_POSTGRESQL = ("usuario", "senha", "host", "port", "dbname")
CAMINHO_ESQUEMA = Path(__file__).with_name("esquema_pacientes.sql")


class RepositorioPacientes:
    def __init__(self, diretorio_credenciais):
        carregador = CarregadorCredenciais(diretorio_credenciais)
        self._config = carregador.obter("postgresql", CHAVES_POSTGRESQL)
        self._conector = ConectorPostgre(self._config)

    def garantir_estrutura(self):
        self._conector.conectar("PostgreSQL: conferindo a tabela de pacientes.")
        try:
            executor = ExecutorPostgre(self._conector)
            for sentenca in _ler_sentencas(CAMINHO_ESQUEMA):
                executor.executar(sentenca)
            self._conector.commit()
            logging.info("Tabela pacientes_agendamento_consultas conferida.")
        except Exception:
            if self._conector.conexao:
                self._conector.conexao.rollback()
            raise
        finally:
            self._conector.desconectar()

    def inserir(self, paciente):
        self._conector.conectar("PostgreSQL: gravando paciente extraído do IDS.")
        try:
            executor = ExecutorPostgre(self._conector)
            existente = executor.executar_select(
                SELECT_PACIENTE_EXISTE,
                (
                    paciente["nm_paciente"],
                    paciente["dt_atendimento"],
                    paciente["nr_cns"] or "",
                ),
            )
            if existente:
                if self._preencher_data_hora(executor, paciente):
                    self._conector.commit()
                    logging.info(
                        "Data e hora gravadas para %s: %s %s",
                        paciente["nm_paciente"],
                        paciente["ds_data"],
                        paciente["ds_hora"],
                    )
                    return True
                logging.info(
                    "Paciente já gravado nesta data: %s", paciente["nm_paciente"]
                )
                return False
            executor.executar(
                INSERT_PACIENTE,
                (
                    paciente["nm_paciente"],
                    paciente["dt_nascimento"],
                    paciente["ds_idade"],
                    paciente["nr_cns"] or None,
                    paciente["ie_sexo"] or None,
                    paciente["nr_telefone"] or None,
                    paciente["nr_telefone_celular"] or None,
                    paciente["ds_data"] or None,
                    paciente["ds_hora"] or None,
                    paciente["dt_atendimento"],
                ),
            )
            self._conector.commit()
            logging.info("Paciente gravado: %s", paciente["nm_paciente"])
            return True
        except Exception:
            if self._conector.conexao:
                self._conector.conexao.rollback()
            raise
        finally:
            self._conector.desconectar()

    def _preencher_data_hora(self, executor, paciente):
        if not paciente["ds_data"] or not paciente["ds_hora"]:
            return False
        atualizados = executor.executar(
            UPDATE_DATA_HORA_PACIENTE,
            (
                paciente["ds_data"],
                paciente["ds_hora"],
                paciente["nm_paciente"],
                paciente["dt_atendimento"],
                paciente["nr_cns"] or "",
            ),
        )
        return atualizados > 0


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
