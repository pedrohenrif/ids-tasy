# Neste projeto a especialidade do encaminhamento é fixa.
# Outros setores entram em processos separados.
ESPECIALIDADE_CARDIOLOGIA_IDS = "18 - MEDICO CARDIOLOGISTA"
CID_PADRAO_IDS = "Z000"
CID_PADRAO_TEXTO = "Z000 - EXAME MEDICO GERAL"
SAIDA_SEM_ENCAMINHAMENTO_IDS = "98 - SEM ENCAMINHAMENTO"


class DeParaClinico:
    """Traduz a evolução do Tasy para o que o IDS recebe.

    A especialidade deste projeto já é a constante acima.
    O filtro de unidade e setor da cardiologia espera o usuário desse setor.
    """

    def traduzir(self, evolucao):
        return evolucao
