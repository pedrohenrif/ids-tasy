import logging
import os
from datetime import datetime
from time import time

from banco_de_dados.postgresql.repositorio_pacientes import RepositorioPacientes
from gmail.corpo_email import CorpoEmail
from gmail.disparador_gmail import DisparadorGmail
from ids.ids import Ids
from log import log

VERSAO = "V20260923"
DIRETORIO_RAIZ = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_CREDENCIAIS = os.path.join(DIRETORIO_RAIZ, "credenciais.ini")
DIRETORIO_LOGS = os.path.join(DIRETORIO_RAIZ, "Logs")
DIRETORIO_PLANILHA_EMAIL = os.path.join(DIRETORIO_RAIZ, "email_destinatario.xlsx")

def _enviar_relatorio(credenciais, planilha, versao, pacientes, duracao, falha):
    try:
        corpo = CorpoEmail().construir(versao, pacientes, duracao, falha)
        DisparadorGmail(credenciais, planilha).disparar_email(
            "GA-API-ExtraiDadosPacienteIDS - Relatório de execução",
            corpo,
        )
    except Exception as erro:
        logging.error("Falha ao enviar o e-mail do relatório: %s", erro)


cd_processo = datetime.now().strftime("%Y%m%d-%H%M%S")
log_filename = os.path.join(
    DIRETORIO_LOGS, f"{cd_processo}_GA-API-ExtraiDadosPacienteIDS.txt"
)
start_time = time()
ids = None
pacientes_relatorio = []
falha = None

os.makedirs(DIRETORIO_LOGS, exist_ok=True)
log.iniciar_logging(log_filename)
logging.info(
    "--- Iniciando automação 'GA-API-ExtraiDadosPacienteIDS' %s - %s ---",
    VERSAO,
    cd_processo,
)

try:
    repositorio = RepositorioPacientes(DIRETORIO_CREDENCIAIS)
    repositorio.garantir_estrutura()
    ids = Ids(DIRETORIO_CREDENCIAIS)
    ids.iniciar_chrome()
    ids.realizar_login()
    ids.filtrar_atendimentos_do_dia()
    def registrar_paciente(paciente):
        repositorio.inserir(paciente)
        pacientes_relatorio.append(dict(paciente))

    ids.coletar_pacientes(registrar_paciente)
except Exception as mensagem_excecao:
    falha = mensagem_excecao
    logging.error("Falha durante a extração no IDS: %s", mensagem_excecao)
finally:
    if ids:
        ids.encerrar_chrome()
    _enviar_relatorio(
        DIRETORIO_CREDENCIAIS,
        DIRETORIO_PLANILHA_EMAIL,
        VERSAO,
        pacientes_relatorio,
        time() - start_time,
        falha,
    )
    logging.info("--- Execução finalizada ---")
    log.finalizar_logging(log_filename, start_time)
    if falha:
        raise falha
