import logging

import psycopg2

from fila.postgresql.excecoes import ErroGerenciadorPostgre


class ConectorPostgre:
    def __init__(self, config):
        self.config = config
        self.conexao = None

    def conectar(self, descricao=None):
        try:
            self.conexao = psycopg2.connect(
                user=self.config["usuario"],
                password=self.config["senha"],
                host=self.config["host"],
                port=self.config["port"],
                dbname=self.config["dbname"],
            )
            self.conexao.set_client_encoding("UTF8")
            if descricao:
                logging.info(descricao)
        except psycopg2.Error as erro:
            detalhe = " ".join(
                str(parte) for parte in getattr(erro, "args", ()) if parte
            ) or getattr(erro, "pgerror", None)
            if not detalhe:
                detalhe = (
                    "autenticação recusada ou servidor inacessível. "
                    "Confira usuário, senha, host, porta e o nome do banco."
                )
            raise ErroGerenciadorPostgre(
                f"Erro ao conectar com o PostgreSQL ({self.config['dbname']}): {detalhe}"
            ) from erro

    def desconectar(self):
        if not self.conexao:
            return
        try:
            self.conexao.close()
        except psycopg2.Error as erro:
            raise ErroGerenciadorPostgre(
                f"Erro ao fechar a conexão com o PostgreSQL: {erro}"
            ) from erro
        finally:
            self.conexao = None

    def commit(self):
        if not self.conexao:
            raise ErroGerenciadorPostgre("Conexão ao PostgreSQL não estabelecida.")
        try:
            self.conexao.commit()
        except psycopg2.Error as erro:
            raise ErroGerenciadorPostgre(
                f"Erro ao realizar o commit no PostgreSQL: {erro}"
            ) from erro

    def rollback(self):
        if not self.conexao:
            return
        try:
            self.conexao.rollback()
        except psycopg2.Error as erro:
            raise ErroGerenciadorPostgre(
                f"Erro ao realizar o rollback no PostgreSQL: {erro}"
            ) from erro
