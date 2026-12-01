import logging

import psycopg2

from banco_de_dados.excecoes import ErroGerenciadorPostgre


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
            raise ErroGerenciadorPostgre(
                f"Erro ao conectar com o PostgreSQL ({self.config['dbname']}): {erro}"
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
