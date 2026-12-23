import logging
import re
from datetime import datetime, timedelta

import oracledb

from configuracao.carregador_credenciais import CarregadorCredenciais
from dominio.evolucao import Encaminhamento, EvolucaoClinica, ExameSolicitado, Prescricao
from extracao.oracle.consultas import (
    CONSULTA_ATENDIMENTOS_POR_NOME,
    CONSULTA_ATENDIMENTO_POR_NUMERO,
    CONSULTA_DESCRICAO_CID,
    CONSULTA_DESCRICAO_ESPECIALIDADE,
    CONSULTA_ENCAMINHAMENTOS_ATENDIMENTO,
    CONSULTA_EVOLUCOES_ATENDIMENTO,
    CONSULTA_ITENS_PEDIDO_EXAME,
    CONSULTA_MEDICO_POR_NOME,
    CONSULTA_PACIENTE_ATENDIMENTO,
    CONSULTA_PEDIDOS_EXAME_ATENDIMENTO,
    CONSULTA_RECEITAS_ATENDIMENTO,
    CONSULTA_TEXTO_EVOLUCAO,
    CONSULTA_TEXTO_RECEITA,
    consulta_atendimentos_do_dia,
)

LADOS_EXAME = {
    "A": "Bilateral (Ambos)",
    "D": "Direito",
    "E": "Esquerdo",
    "I": "Inferior",
    "S": "Superior",
    "N": "Não se aplica",
}
from extracao.oracle.excecoes import ErroExtracaoOracle

CHAVES_ORACLE = ("usuario", "senha", "host", "port", "service_name")


class ExtratorOracle:
    """Lê os atendimentos com alta no dia e o conteúdo clínico de cada um."""

    def __init__(self, diretorio_credenciais):
        carregador = CarregadorCredenciais(diretorio_credenciais)
        self._config = carregador.obter("oracle", CHAVES_ORACLE)
        self.conexao = None
        self._catalogo_especialidade = None
        self._catalogo_cid = None

    def extrair(self, codigos_medicos):
        consulta, parametros = consulta_atendimentos_do_dia(codigos_medicos)
        self._conectar()
        try:
            atendimentos = self._executar(consulta, parametros)
            logging.info(
                "Atendimentos com alta no dia dos médicos ativos: %s",
                len(atendimentos),
            )
            evolucoes = []
            for atendimento in atendimentos:
                evolucao = self._extrair_atendimento(atendimento["nr_atendimento"])
                if evolucao:
                    evolucoes.append(evolucao)
            return evolucoes
        finally:
            self._desconectar()

    def localizar_medico(self, nome):
        self._conectar()
        try:
            return self._executar(CONSULTA_MEDICO_POR_NOME, {"nome": nome})
        finally:
            self._desconectar()

    def extrair_paciente(self, identificador, data_atendimento=None):
        """Lê um atendimento: pelo número, ou pelo nome na data da alta."""
        self._conectar()
        try:
            if str(identificador).strip().isdigit():
                encontrados = self._executar(
                    CONSULTA_ATENDIMENTO_POR_NUMERO,
                    {"nr_atendimento": int(str(identificador).strip())},
                )
            else:
                dia = data_atendimento or datetime.now()
                inicio = datetime(dia.year, dia.month, dia.day)
                encontrados = self._executar(
                    CONSULTA_ATENDIMENTOS_POR_NOME,
                    {
                        "nome": identificador.strip(),
                        "inicio": inicio,
                        "fim": inicio + timedelta(days=1),
                    },
                )
            return [
                (
                    str(linha["nr_atendimento"]),
                    self._extrair_atendimento(linha["nr_atendimento"]),
                )
                for linha in encontrados
            ]
        finally:
            self._desconectar()

    def _extrair_atendimento(self, nr_atendimento):
        pacientes = self._executar(
            CONSULTA_PACIENTE_ATENDIMENTO,
            {"nr_atendimento": nr_atendimento},
        )
        if not pacientes:
            logging.error("Atendimento %s sem paciente no Tasy.", nr_atendimento)
            return None

        notas = self._executar(
            CONSULTA_EVOLUCOES_ATENDIMENTO,
            {"nr_atendimento": nr_atendimento},
        )
        receitas = self._executar(
            CONSULTA_RECEITAS_ATENDIMENTO,
            {"nr_atendimento": nr_atendimento},
        )
        encaminhamentos = [
            self._com_descricoes(linha)
            for linha in self._executar(
                CONSULTA_ENCAMINHAMENTOS_ATENDIMENTO,
                {"nr_atendimento": nr_atendimento},
            )
        ]
        exames = self._exames_do_atendimento(nr_atendimento)
        return _montar_evolucao(
            pacientes[0],
            [_texto_nota(self, nota) for nota in notas],
            [_texto_receita(self, receita) for receita in receitas],
            encaminhamentos,
            exames,
        )

    def _exames_do_atendimento(self, nr_atendimento):
        exames = []
        pedidos = self._executar(
            CONSULTA_PEDIDOS_EXAME_ATENDIMENTO,
            {"nr_atendimento": nr_atendimento},
        )
        for pedido in pedidos:
            itens = self._executar(
                CONSULTA_ITENS_PEDIDO_EXAME,
                {"nr_seq_pedido": pedido["nr_sequencia"]},
            )
            for item in itens:
                exame = _exame(item, pedido["nr_sequencia"])
                if exame:
                    exames.append(exame)
        return exames

    def _conectar(self):
        dsn = "{host}:{port}/{service_name}".format(**self._config)
        try:
            self.conexao = oracledb.connect(
                user=self._config["usuario"],
                password=self._config["senha"],
                dsn=dsn,
            )
            logging.info("Oracle: conexão de leitura aberta.")
        except oracledb.Error as erro:
            raise ErroExtracaoOracle(f"Erro ao conectar no Oracle do Tasy: {erro}") from erro

    def _desconectar(self):
        if not self.conexao:
            return
        try:
            self.conexao.close()
        except oracledb.Error as erro:
            raise ErroExtracaoOracle(f"Erro ao fechar a conexão com o Oracle: {erro}") from erro
        finally:
            self.conexao = None

    def _executar(self, consulta, parametros=None):
        try:
            with self.conexao.cursor() as cursor:
                cursor.execute(consulta, parametros or {})
                if not cursor.description:
                    return []
                colunas = [item[0].lower() for item in cursor.description]
                return [
                    {
                        coluna: _materializar(valor)
                        for coluna, valor in zip(colunas, linha)
                    }
                    for linha in cursor.fetchall()
                ]
        except oracledb.Error as erro:
            raise ErroExtracaoOracle(f"Erro ao ler o Tasy: {erro}") from erro

    def _com_descricoes(self, linha):
        resolvida = dict(linha)
        codigo_especialidade = linha.get("cd_especialidade")
        resolvida["especialidade"] = self._descrever(
            "_catalogo_especialidade",
            CONSULTA_DESCRICAO_ESPECIALIDADE,
            {"cd_especialidade": codigo_especialidade},
            codigo_especialidade,
        )
        codigo_cid = linha.get("cd_cid")
        descricao_cid = self._descrever(
            "_catalogo_cid",
            CONSULTA_DESCRICAO_CID,
            {"cd_cid": codigo_cid},
            codigo_cid,
        )
        codigo_cid = str(codigo_cid or "").strip()
        if descricao_cid and codigo_cid and descricao_cid != codigo_cid:
            resolvida["cid_texto"] = f"{codigo_cid} - {descricao_cid}"
        else:
            resolvida["cid_texto"] = descricao_cid
        return resolvida

    def _descrever(self, cache, consulta, parametros, codigo):
        codigo = str(codigo or "").strip()
        if not codigo or getattr(self, cache) is False:
            return codigo
        try:
            linhas = self._executar(consulta, parametros)
        except ErroExtracaoOracle as erro:
            if "ORA-00904" in str(erro) or "ORA-00942" in str(erro):
                setattr(self, cache, False)
                logging.error(
                    "Descrição não encontrada no catálogo. A fila segue com o código. %s",
                    erro,
                )
                return codigo
            raise
        setattr(self, cache, True)
        if not linhas:
            return codigo
        descricao = _como_texto(next(iter(linhas[0].values()))).strip()
        return descricao or codigo


def _texto_nota(extrator, nota):
    return extrator._executar(
        CONSULTA_TEXTO_EVOLUCAO,
        {"cd_evolucao": nota["cd_evolucao"]},
    )


def _texto_receita(extrator, receita):
    return extrator._executar(
        CONSULTA_TEXTO_RECEITA,
        {"nr_sequencia": receita["nr_sequencia"]},
    )


def _montar_evolucao(paciente, notas, receitas, encaminhamentos=None, exames=None):
    conduta = "\n\n".join(
        texto for texto in (_primeiro_texto(nota) for nota in notas) if texto
    )
    prescricoes = [
        Prescricao(texto)
        for texto in (_primeiro_texto(receita) for receita in receitas)
        if texto
    ]
    itens_encaminhamento = [
        item
        for item in (_encaminhamento(linha) for linha in encaminhamentos or [])
        if item
    ]
    itens_exame = list(exames or [])
    if not conduta and not prescricoes and not itens_encaminhamento and not itens_exame:
        return None
    return EvolucaoClinica(
        nome=paciente.get("nm_pessoa_fisica"),
        data_nascimento=_data(paciente.get("dt_nascimento")),
        data_atendimento=_data(paciente.get("dt_entrada")),
        chave_origem=str(paciente.get("nr_atendimento")),
        conduta=conduta,
        prescricoes=prescricoes,
        encaminhamentos=itens_encaminhamento,
        exames=itens_exame,
        cd_medico=paciente.get("cd_medico_resp"),
        nm_medico=paciente.get("nm_medico"),
    )


def _exame(linha, pedido):
    codigo = str(linha.get("cd_procedimento") or "").strip()
    descricao = str(linha.get("ds_procedimento") or linha.get("ds_exame_sem_cad") or "").strip()
    if not codigo and not descricao:
        return None
    lado = str(linha.get("ie_lado") or "").strip().upper()
    return ExameSolicitado(
        codigo=codigo,
        descricao=descricao or codigo,
        lado=lado,
        lado_texto=LADOS_EXAME.get(lado, lado),
        quantidade=linha.get("qt_exame"),
        pedido=pedido,
    )


def _encaminhamento(linha):
    especialidade = str(
        linha.get("especialidade") or linha.get("cd_especialidade") or ""
    ).strip()
    justificativa = _texto_encaminhamento(linha)
    cid = str(linha.get("cid_texto") or linha.get("cd_cid") or "").strip()
    if not especialidade and not justificativa and not cid:
        return None
    return Encaminhamento(
        especialidade=especialidade,
        justificativa=justificativa,
        cid=cid,
    )


def _texto_encaminhamento(linha):
    """O texto do encaminhamento sai da observação. Sem observação, usa a justificativa."""
    observacao = _texto_limpo(linha.get("ds_observacao"))
    if observacao:
        return observacao
    return _texto_limpo(linha.get("ds_justificativa"))


def _texto_limpo(valor):
    texto = _como_texto(valor)
    texto = re.sub(r"(?i)<br\s*/?>", "\n", texto)
    texto = re.sub(r"(?i)</p>", "\n", texto)
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = texto.replace("&nbsp;", " ")
    linhas = [" ".join(linha.split()) for linha in texto.splitlines()]
    return "\n".join(linha for linha in linhas if linha).strip()


def _primeiro_texto(linhas):
    if not linhas:
        return ""
    return _como_texto(next(iter(linhas[0].values()))).strip()


def _materializar(valor):
    if callable(getattr(valor, "read", None)):
        return _como_texto(valor)
    return valor


def _como_texto(valor):
    if valor is None:
        return ""
    leitura = getattr(valor, "read", None)
    if callable(leitura):
        conteudo = leitura()
        if isinstance(conteudo, bytes):
            return conteudo.decode("utf-8", errors="replace")
        return conteudo or ""
    return str(valor)


def _data(valor):
    if isinstance(valor, datetime):
        return valor.date()
    return valor
