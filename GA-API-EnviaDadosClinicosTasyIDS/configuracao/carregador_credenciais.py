import configparser
import os

from configuracao.excecoes import ErroConfigParser


class CarregadorCredenciais:
    """Lê seções do credenciais.ini sem interpolar '%' na senha."""

    def __init__(self, diretorio_credenciais):
        self._config = configparser.ConfigParser(interpolation=None)
        self._ler_arquivo(diretorio_credenciais)

    def _ler_arquivo(self, diretorio_credenciais):
        try:
            if not os.path.isfile(diretorio_credenciais):
                raise ErroConfigParser(
                    f'Arquivo de credenciais não encontrado: "{diretorio_credenciais}"'
                )

            lidos = self._config.read(diretorio_credenciais, encoding="utf-8")
            if not lidos:
                raise ErroConfigParser(
                    f'Não foi possível ler "credenciais.ini": {diretorio_credenciais}'
                )
        except (configparser.Error, OSError) as erro:
            mensagem_erro = f'Erro ao tentar ler "credenciais.ini": {erro}'
            raise ErroConfigParser(mensagem_erro) from erro

    def obter(self, secao, chaves):
        if not self._config.has_section(secao):
            raise ErroConfigParser(f'Seção [{secao}] não encontrada em "credenciais.ini".')

        valores = {}
        for chave in chaves:
            if not self._config.has_option(secao, chave):
                raise ErroConfigParser(
                    f'Chave "{chave}" ausente na seção [{secao}] de "credenciais.ini".'
                )
            valor = self._config.get(secao, chave).strip()
            if not valor:
                raise ErroConfigParser(
                    f'Chave "{chave}" vazia na seção [{secao}] de "credenciais.ini".'
                )
            valores[chave] = valor
        return valores

    def diagnosticar(self, secoes):
        relatorio = []
        for secao, chaves in secoes.items():
            if not self._config.has_section(secao):
                relatorio.append((secao, "ausente"))
                continue
            vazias = [
                chave
                for chave in chaves
                if not self._config.has_option(secao, chave)
                or not self._config.get(secao, chave).strip()
            ]
            if vazias:
                relatorio.append((secao, "incompleta: " + ", ".join(vazias)))
            else:
                relatorio.append((secao, "preenchida"))
        return relatorio
