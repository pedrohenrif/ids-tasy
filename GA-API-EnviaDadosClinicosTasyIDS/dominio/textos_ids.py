def textos_para_ids(evolucao):
    """Monta a nota e o encaminhamento sem separar o texto da evolução.

    A receita permanece na nota. O encaminhamento usa a justificativa
    já registrada na tela própria do Tasy.
    """
    nota = (evolucao.conduta or "").strip()
    receitas = []
    for receita in evolucao.prescricoes:
        texto = (receita.descricao or "").strip()
        if texto and texto not in nota:
            receitas.append(texto)
    conduta = "\n\n".join(parte for parte in (nota, "\n\n".join(receitas)) if parte)
    exames = "\n".join(
        item.justificativa.strip()
        for item in evolucao.encaminhamentos
        if (item.justificativa or "").strip()
    )
    return exames, conduta
