import os
import time

from fila.postgresql.excecoes import ErroGerenciadorPostgre


class TravaExecucao:
    """Impede duas gravações ou extrações ao mesmo tempo neste computador."""

    def __init__(self, diretorio_logs, nome="execucao.lock", espera=0):
        self.caminho = os.path.join(diretorio_logs, nome)
        self.espera = espera
        self._arquivo = None

    def __enter__(self):
        os.makedirs(os.path.dirname(self.caminho), exist_ok=True)
        limite = time.time() + self.espera
        while True:
            try:
                self._arquivo = os.open(
                    self.caminho,
                    os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                )
                os.write(self._arquivo, str(os.getpid()).encode("ascii"))
                return self
            except FileExistsError:
                if time.time() >= limite:
                    raise ErroGerenciadorPostgre(
                        "Já existe uma extração ou gravação em andamento."
                    )
                time.sleep(0.4)

    def __exit__(self, *_erro):
        if self._arquivo is not None:
            os.close(self._arquivo)
            self._arquivo = None
        try:
            os.remove(self.caminho)
        except OSError:
            pass
        return False
