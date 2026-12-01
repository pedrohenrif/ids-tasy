"""Apaga logs com mais de 30 dias.

Roda separado da extração e da gravação no IDS:

    .\\venv\\Scripts\\python.exe limpar_logs.py
"""

import logging
import os
from datetime import datetime, timedelta

from fila.postgresql.repositorio_fila import RepositorioFila

DIAS = 30
DIRETORIO_RAIZ = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_LOGS = os.path.join(DIRETORIO_RAIZ, "Logs")
DIRETORIO_CREDENCIAIS = os.path.join(DIRETORIO_RAIZ, "credenciais.ini")


def limpar_arquivos(limite):
    if not os.path.isdir(DIRETORIO_LOGS):
        return 0
    apagados = 0
    for nome in os.listdir(DIRETORIO_LOGS):
        caminho = os.path.join(DIRETORIO_LOGS, nome)
        if not os.path.isfile(caminho):
            continue
        alterado = datetime.fromtimestamp(os.path.getmtime(caminho))
        if alterado >= limite:
            continue
        os.remove(caminho)
        apagados += 1
        logging.info("Arquivo apagado: %s", nome)
    return apagados


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
    limite = datetime.now() - timedelta(days=DIAS)
    arquivos = limpar_arquivos(limite)
    try:
        registros = RepositorioFila(DIRETORIO_CREDENCIAIS).apagar_logs_anteriores(limite)
    except Exception as erro:
        logging.error("Falha ao apagar os registros de log: %s", erro)
        registros = 0
    logging.info(
        "Limpeza concluída. Arquivos: %s. Registros: %s. Limite: %s.",
        arquivos,
        registros,
        limite.strftime("%d/%m/%Y"),
    )


if __name__ == "__main__":
    main()
