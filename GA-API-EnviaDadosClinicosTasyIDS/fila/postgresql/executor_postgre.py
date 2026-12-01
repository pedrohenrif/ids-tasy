import psycopg2

from fila.postgresql.excecoes import ErroGerenciadorPostgre


class ExecutorPostgre:
    def __init__(self, conector):
        self.conector = conector

    def executar(self, comando, parametros=None):
        self._exigir_conexao()
        try:
            with self.conector.conexao.cursor() as cursor:
                if parametros is None:
                    cursor.execute(comando)
                else:
                    cursor.execute(comando, parametros)
                return cursor.rowcount
        except psycopg2.Error as erro:
            raise ErroGerenciadorPostgre(
                f"Erro ao executar instrução SQL no PostgreSQL: {erro}"
            ) from erro

    def executar_select(self, consulta, parametros=None):
        self._exigir_conexao()
        try:
            with self.conector.conexao.cursor() as cursor:
                cursor.execute(consulta, parametros or ())
                return cursor.fetchall()
        except psycopg2.Error as erro:
            raise ErroGerenciadorPostgre(
                f"Erro ao executar a consulta SQL no PostgreSQL: {erro}"
            ) from erro

    def _exigir_conexao(self):
        if not self.conector.conexao:
            raise ErroGerenciadorPostgre("Conexão ao PostgreSQL não estabelecida.")
