def agrupar_por_medico(itens, medicos):
    """Agrupa a fila pelo médico e ordena pela sequência cadastrada."""

    def ordem(item):
        codigo = item["evolucao"].cd_medico or ""
        medico = medicos.get(codigo)
        if not medico or not medico.get("ie_ativo"):
            return (1, 10**9, "", codigo, item["id"])
        return (
            0,
            medico.get("nr_ordem") or 0,
            (medico.get("nm_medico") or "").casefold(),
            codigo,
            item["id"],
        )

    grupos = []
    for item in sorted(itens, key=ordem):
        codigo = item["evolucao"].cd_medico or ""
        if not grupos or grupos[-1]["cd_medico"] != codigo:
            grupos.append(
                {
                    "cd_medico": codigo,
                    "medico": medicos.get(codigo),
                    "itens": [],
                }
            )
        grupos[-1]["itens"].append(item)
    return grupos


def motivo_sem_acesso(grupo):
    medico = grupo.get("medico")
    if not grupo.get("cd_medico"):
        return "Atendimento sem médico responsável no Tasy."
    if not medico or not medico.get("usuario_ids") or not medico.get("senha_ids"):
        return "Médico sem acesso ao IDS cadastrado."
    if not medico.get("ie_ativo"):
        return "Médico inativo no cadastro de acesso ao IDS."
    return ""
