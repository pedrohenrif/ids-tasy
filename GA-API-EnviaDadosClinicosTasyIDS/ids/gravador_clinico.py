from dominio.textos_ids import textos_para_ids
from ids.abas_atendimento import NavegadorAbasIds
from ids.excecoes import ErroTelaIdsNaoMapeada


class GravadorClinicoIds:
    """Preenche a nota e o encaminhamento depois que o paciente foi localizado."""

    def __init__(self, sessao, diretorio_logs=None, permitir_gravacao=False):
        self.sessao = sessao
        self.diretorio_logs = diretorio_logs
        self.permitir_gravacao = permitir_gravacao

    def gravar(self, evolucao):
        if not self.permitir_gravacao:
            raise ErroTelaIdsNaoMapeada(
                "A gravação do dia inteiro ainda não está liberada. "
                "Use o comando paciente para integrar um atendimento. "
                f"Atendimento {evolucao.chave_origem} permanece na fila."
            )
        exames, conduta = textos_para_ids(evolucao)
        NavegadorAbasIds(self.sessao, self.diretorio_logs).gravar_consulta(
            evolucao.nome,
            exames,
            conduta,
        )
