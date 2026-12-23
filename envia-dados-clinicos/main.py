import logging
import os
import sys
from datetime import datetime
from time import time

from log import log
from orquestrador import Orquestrador

VERSAO = "V20261124"
NOME = "envia-dados-clinicos"
DIRETORIO_RAIZ = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_SITE = os.path.join(os.path.dirname(DIRETORIO_RAIZ), "site-dados-clinicos")
DIRETORIO_CREDENCIAIS = os.path.join(DIRETORIO_RAIZ, "credenciais.ini")
DIRETORIO_LOGS = os.path.join(DIRETORIO_RAIZ, "Logs")
DIRETORIO_PLANILHA_EMAIL = os.path.join(DIRETORIO_RAIZ, "email_destinatario.xlsx")
COMANDOS = (
    "status",
    "login",
    "fila",
    "extrair",
    "consumir",
    "exames",
    "localizar",
    "mapear",
    "paciente",
    "ciclo",
    "portal",
    "semear",
)
ETAPAS_RELATORIO = {
    "extrair": "Extração dos dados clínicos do Tasy",
    "consumir": "Gravação dos dados clínicos no IDS",
    "exames": "Cadastro dos exames no IDS",
    "paciente": "Integração de um paciente",
}


def _comando():
    if len(sys.argv) == 1:
        return "status"
    informado = sys.argv[1].strip().lower()
    if informado not in COMANDOS:
        raise SystemExit(
            f'Comando "{informado}" desconhecido. Use: {", ".join(COMANDOS)}.'
        )
    return informado


def main():
    comando = _comando()
    cd_processo = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_filename = os.path.join(DIRETORIO_LOGS, f"{cd_processo}_{NOME}.txt")
    start_time = time()
    falha = None

    os.makedirs(DIRETORIO_LOGS, exist_ok=True)
    log.iniciar_logging(log_filename)
    logging.info("--- Iniciando '%s' %s - %s ---", NOME, VERSAO, cd_processo)
    logging.info("Comando: %s", comando)

    orquestrador = Orquestrador(DIRETORIO_CREDENCIAIS, DIRETORIO_LOGS)
    try:
        if comando == "localizar":
            nome = " ".join(sys.argv[2:]).strip() or None
            orquestrador.localizar(nome)
        elif comando == "mapear":
            partes = sys.argv[2:]
            data_texto = None
            if partes and len(partes[-1]) == 10 and partes[-1][2] == "/" and partes[-1][5] == "/":
                data_texto = partes.pop()
            nome = " ".join(partes).strip()
            orquestrador.mapear(nome, data_texto)
        elif comando == "ciclo":
            from agendador import executar_ciclo

            executar_ciclo(DIRETORIO_CREDENCIAIS, DIRETORIO_LOGS)
        elif comando == "portal":
            if DIRETORIO_SITE not in sys.path:
                sys.path.insert(0, DIRETORIO_SITE)
            from aplicativo import iniciar_portal

            iniciar_portal(DIRETORIO_CREDENCIAIS, DIRETORIO_LOGS)
        elif comando == "semear":
            caminho = os.path.join(DIRETORIO_RAIZ, "seed_medicos.ini")
            orquestrador.semear_medicos(caminho)
        elif comando == "paciente":
            partes = sys.argv[2:]
            if not partes:
                raise SystemExit(
                    'Informe o número do atendimento ou o nome. '
                    'Exemplo: paciente 3103290 ou paciente "Nome do Paciente" 24/11/2026.'
                )
            data_texto = None
            if len(partes[-1]) == 10 and partes[-1][2] == "/" and partes[-1][5] == "/":
                data_texto = partes.pop()
            identificador = " ".join(partes).strip()
            orquestrador.integrar_paciente(identificador, data_texto)
        else:
            getattr(
                orquestrador,
                {
                    "status": "status",
                    "login": "login",
                    "fila": "preparar_fila",
                    "extrair": "extrair",
                    "consumir": "consumir",
                    "exames": "cadastrar_exames",
                }[comando],
            )()
    except Exception as mensagem_excecao:
        falha = mensagem_excecao
        logging.error("Falha durante '%s': %s", comando, mensagem_excecao)
    finally:
        if comando in ETAPAS_RELATORIO:
            _enviar_relatorio(
                ETAPAS_RELATORIO[comando],
                orquestrador.linhas_relatorio,
                time() - start_time,
                falha,
            )
        _registrar_log(cd_processo, comando, log_filename, start_time, falha)
        logging.info("--- Execução finalizada ---")
        log.finalizar_logging(log_filename, start_time)
        if falha:
            raise falha


def _registrar_log(cd_processo, comando, log_filename, start_time, falha):
    from datetime import datetime

    from fila.postgresql.repositorio_fila import RepositorioFila

    fim = datetime.now()
    try:
        RepositorioFila(DIRETORIO_CREDENCIAIS).registrar_log(
            {
                "cd_processo": cd_processo,
                "comando": comando,
                "versao": VERSAO,
                "inicio": datetime.fromtimestamp(start_time),
                "fim": fim,
                "duracao": round(fim.timestamp() - start_time, 2),
                "status": "erro" if falha else "ok",
                "arquivo": os.path.basename(log_filename),
                "erro": None if falha is None else str(falha),
            }
        )
    except Exception as erro:
        logging.error("Falha ao gravar o log da execução: %s", erro)


def _enviar_relatorio(etapa, linhas, duracao, falha):
    from gmail.corpo_email import CorpoEmail
    from gmail.disparador_gmail import DisparadorGmail

    try:
        corpo = CorpoEmail().construir(VERSAO, etapa, linhas, duracao, falha)
        DisparadorGmail(DIRETORIO_CREDENCIAIS, DIRETORIO_PLANILHA_EMAIL).disparar_email(
            f"{NOME} - Relatório de execução",
            corpo,
        )
    except Exception as erro:
        logging.error("Falha ao enviar o e-mail do relatório: %s", erro)


if __name__ == "__main__":
    main()
