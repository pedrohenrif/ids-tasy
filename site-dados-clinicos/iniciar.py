import os
import sys

DIRETORIO_SITE = os.path.dirname(os.path.abspath(__file__))
DIRETORIO_API = os.path.join(os.path.dirname(DIRETORIO_SITE), "envia-dados-clinicos")

if DIRETORIO_API not in sys.path:
    sys.path.insert(0, DIRETORIO_API)
if DIRETORIO_SITE not in sys.path:
    sys.path.insert(0, DIRETORIO_SITE)

from aplicativo import iniciar_portal


if __name__ == "__main__":
    iniciar_portal(
        os.path.join(DIRETORIO_API, "credenciais.ini"),
        os.path.join(DIRETORIO_API, "Logs"),
    )
