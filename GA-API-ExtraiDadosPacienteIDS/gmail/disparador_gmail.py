import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

import openpyxl

from configuracao.carregador_credenciais import CarregadorCredenciais
from gmail.excecoes import ErroAutenticacaoSMTP, ErroDisparadorGmail

CHAVES_GMAIL = ("email_remetente", "senha_remetente")


class DisparadorGmail:
    """Envia o relatório da execução pelo Gmail."""

    def __init__(self, diretorio_credenciais, diretorio_planilha):
        self.arquivo_credenciais = diretorio_credenciais
        self.arquivo_planilha = diretorio_planilha
        credenciais = CarregadorCredenciais(diretorio_credenciais).obter("gmail", CHAVES_GMAIL)
        self.email_remetente = credenciais["email_remetente"]
        self.senha_remetente = credenciais["senha_remetente"]

    def obter_lista_destinatarios(self):
        try:
            planilha = openpyxl.load_workbook(self.arquivo_planilha).active
            cabecalho = planilha.cell(row=1, column=1).value
            internos = []
            externos = []
            for linha in planilha.iter_rows(values_only=True):
                email = (linha[0] or "").strip() if linha and linha[0] else ""
                if not email or email == cabecalho:
                    continue
                if email.casefold().endswith("@ghr.com.br"):
                    internos.append(email)
                else:
                    externos.append(email)
            return internos, externos
        except OSError as erro:
            mensagem = f"Erro ao ler a planilha de destinatários: {erro}"
            logging.error(mensagem)
            raise ErroDisparadorGmail(mensagem) from erro

    def disparar_email(self, assunto, corpo):
        logging.info("--- Enviando e-mail ---")
        try:
            internos, externos = self.obter_lista_destinatarios()
            if not internos and not externos:
                logging.info("Nenhum destinatário na planilha. E-mail não enviado.")
                return
            self._enviar(assunto, corpo, internos, "destinatários @ghr.com.br")
            self._enviar(assunto, corpo, externos, "destinatários externos")
        except ErroAutenticacaoSMTP:
            raise
        except Exception as erro:
            mensagem = f"Falha ao enviar e-mail: {erro}"
            logging.error(mensagem)
            raise ErroDisparadorGmail(mensagem) from erro

    def _enviar(self, assunto, corpo, destinatarios, descricao):
        if not destinatarios:
            return
        servidor = self._conectar()
        try:
            mensagem = self._mensagem(assunto, corpo, destinatarios)
            servidor.sendmail(self.email_remetente, destinatarios, mensagem.as_string())
            logging.info("E-mail enviado para %s: %s", descricao, ", ".join(destinatarios))
        finally:
            servidor.quit()

    def _conectar(self):
        logging.info("--- Conectando com o Gmail ---")
        servidor = smtplib.SMTP("smtp.gmail.com", 587)
        servidor.starttls()
        try:
            servidor.login(self.email_remetente, self.senha_remetente)
        except smtplib.SMTPAuthenticationError as erro:
            mensagem = f"Erro de autenticação SMTP: {erro}"
            logging.error(mensagem)
            raise ErroAutenticacaoSMTP(mensagem) from erro
        return servidor

    def _mensagem(self, assunto, corpo, destinatarios):
        mensagem = MIMEMultipart()
        mensagem["From"] = formataddr(("API GHR", self.email_remetente))
        mensagem["To"] = ", ".join(destinatarios)
        mensagem["Subject"] = assunto
        mensagem.attach(MIMEText(corpo, "html"))
        return mensagem
