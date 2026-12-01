from tasy.excecoes import ErroFinalizacaoTasy


class FinalizadorAtendimentoTasy:
    """Fecha o atendimento no Tasy somente depois da gravação confirmada no IDS."""

    def finalizar(self, evolucao):
        raise ErroFinalizacaoTasy(
            "O fechamento do atendimento no Tasy ainda não foi definido. "
            f"Paciente preservado sem finalização: {evolucao.nome}."
        )
