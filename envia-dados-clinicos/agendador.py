import logging
import time

from fila.trava import TravaExecucao
from orquestrador import Orquestrador

INTERVALO_SEGUNDOS = 10 * 60


def executar_ciclo(diretorio_credenciais, diretorio_logs, intervalo=INTERVALO_SEGUNDOS):
    logging.info(
        "Ciclo iniciado. A cada %s minutos a extração lê o Tasy e guarda na fila.",
        intervalo // 60,
    )
    logging.info("Este ciclo não grava no IDS. A gravação de teste fica no portal, um paciente por vez.")
    while True:
        orquestrador = Orquestrador(diretorio_credenciais, diretorio_logs)
        try:
            with TravaExecucao(diretorio_logs, espera=30):
                orquestrador.extrair()
        except Exception as erro:
            logging.error("Falha no ciclo de extração: %s", erro)
        logging.info("Próxima extração em %s minutos.", intervalo // 60)
        time.sleep(intervalo)
