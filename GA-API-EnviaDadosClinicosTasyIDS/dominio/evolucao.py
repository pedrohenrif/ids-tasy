from datetime import datetime


class Prescricao:
    def __init__(self, descricao=""):
        self.descricao = descricao or ""


class Encaminhamento:
    def __init__(self, especialidade="", justificativa="", cid="", inclui_fila_sus=False):
        self.especialidade = especialidade or ""
        self.justificativa = justificativa or ""
        self.cid = cid or ""
        self.inclui_fila_sus = bool(inclui_fila_sus)


class EvolucaoClinica:
    """Registro clínico lido do Tasy, ainda sem formato de tela do IDS."""

    def __init__(
        self,
        nome,
        data_nascimento=None,
        data_atendimento=None,
        chave_origem=None,
        conduta="",
        prescricoes=None,
        encaminhamentos=None,
        cd_medico=None,
        nm_medico="",
    ):
        self.nome = (nome or "").strip()
        self.data_nascimento = data_nascimento
        self.data_atendimento = data_atendimento
        self.chave_origem = (chave_origem or "").strip() or None
        self.conduta = conduta or ""
        self.prescricoes = list(prescricoes or [])
        self.encaminhamentos = list(encaminhamentos or [])
        self.cd_medico = str(cd_medico).strip() if cd_medico not in (None, "") else None
        self.nm_medico = (nm_medico or "").strip()

    def para_payload(self):
        return {
            "cd_medico": self.cd_medico or "",
            "nm_medico": self.nm_medico,
            "conduta": self.conduta,
            "prescricoes": [item.descricao for item in self.prescricoes],
            "encaminhamentos": [
                {
                    "especialidade": item.especialidade,
                    "justificativa": item.justificativa,
                    "cid": item.cid,
                    "inclui_fila_sus": item.inclui_fila_sus,
                }
                for item in self.encaminhamentos
            ],
        }


def evolucao_da_fila(registro):
    payload = registro.get("payload") or {}
    chave = registro.get("cd_chave_origem")
    return EvolucaoClinica(
        nome=registro.get("nm_paciente"),
        data_nascimento=_somente_data(registro.get("dt_nascimento")),
        data_atendimento=_somente_data(registro.get("dt_atendimento")),
        chave_origem=None if chave is None else str(chave),
        cd_medico=payload.get("cd_medico"),
        nm_medico=payload.get("nm_medico") or "",
        conduta=payload.get("conduta") or "",
        prescricoes=[Prescricao(item) for item in payload.get("prescricoes") or []],
        encaminhamentos=[
            Encaminhamento(
                especialidade=item.get("especialidade"),
                justificativa=item.get("justificativa"),
                cid=item.get("cid"),
                inclui_fila_sus=item.get("inclui_fila_sus"),
            )
            for item in payload.get("encaminhamentos") or []
        ],
    )


def _somente_data(valor):
    if isinstance(valor, datetime):
        return valor.date()
    return valor
