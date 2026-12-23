ESQUEMA = "TASY"

# DS_EVOLUCAO e DS_RECEITA são LONG. O Oracle não deixa os dois na mesma
# consulta nem junto de JOIN, então o texto é lido à parte.

CONSULTA_MEDICO_POR_NOME = f"""
SELECT
    m.cd_pessoa_fisica,
    pf.nm_pessoa_fisica
FROM {ESQUEMA}.medico m
JOIN {ESQUEMA}.pessoa_fisica pf
    ON pf.cd_pessoa_fisica = m.cd_pessoa_fisica
WHERE UPPER(TRIM(pf.nm_pessoa_fisica)) = UPPER(TRIM(:nome))
"""


def consulta_atendimentos_do_dia(codigos_medicos):
    """Alta do dia só dos médicos ativos com acesso ao IDS."""
    codigos = [str(codigo).strip() for codigo in codigos_medicos if str(codigo).strip()]
    if not codigos:
        raise ValueError("A extração do dia pede ao menos um médico ativo.")
    binds = ", ".join(f":medico_{indice}" for indice in range(len(codigos)))
    consulta = f"""
SELECT ap.nr_atendimento
FROM {ESQUEMA}.atendimento_paciente ap
WHERE ap.dt_alta >= TRUNC(SYSDATE)
  AND ap.dt_alta < TRUNC(SYSDATE) + 1
  AND TO_CHAR(ap.cd_medico_resp) IN ({binds})
"""
    parametros = {
        f"medico_{indice}": codigo for indice, codigo in enumerate(codigos)
    }
    return consulta, parametros

CONSULTA_ATENDIMENTO_POR_NUMERO = f"""
SELECT ap.nr_atendimento
FROM {ESQUEMA}.atendimento_paciente ap
WHERE ap.nr_atendimento = :nr_atendimento
"""

CONSULTA_ATENDIMENTOS_POR_NOME = f"""
SELECT ap.nr_atendimento
FROM {ESQUEMA}.atendimento_paciente ap
JOIN {ESQUEMA}.pessoa_fisica pf
    ON pf.cd_pessoa_fisica = ap.cd_pessoa_fisica
WHERE ap.dt_alta >= :inicio
  AND ap.dt_alta < :fim
  AND UPPER(TRIM(pf.nm_pessoa_fisica)) = UPPER(TRIM(:nome))
ORDER BY ap.nr_atendimento
"""

CONSULTA_PACIENTE_ATENDIMENTO = f"""
SELECT
    ap.nr_atendimento,
    ap.dt_entrada,
    ap.cd_pessoa_fisica,
    ap.cd_medico_resp,
    pf.nm_pessoa_fisica,
    pf.dt_nascimento,
    med.nm_pessoa_fisica AS nm_medico
FROM {ESQUEMA}.atendimento_paciente ap
JOIN {ESQUEMA}.pessoa_fisica pf
    ON pf.cd_pessoa_fisica = ap.cd_pessoa_fisica
LEFT JOIN {ESQUEMA}.pessoa_fisica med
    ON med.cd_pessoa_fisica = ap.cd_medico_resp
WHERE ap.nr_atendimento = :nr_atendimento
"""

CONSULTA_EVOLUCOES_ATENDIMENTO = f"""
SELECT
    ev.cd_evolucao,
    ev.dt_evolucao,
    ev.cd_especialidade
FROM {ESQUEMA}.evolucao_paciente ev
WHERE ev.nr_atendimento = :nr_atendimento
  AND ev.dt_inativacao IS NULL
  AND ev.dt_liberacao IS NOT NULL
ORDER BY ev.dt_evolucao, ev.cd_evolucao
"""

CONSULTA_TEXTO_EVOLUCAO = f"""
SELECT ev.ds_evolucao
FROM {ESQUEMA}.evolucao_paciente ev
WHERE ev.cd_evolucao = :cd_evolucao
"""

CONSULTA_RECEITAS_ATENDIMENTO = f"""
SELECT
    mr.nr_sequencia,
    mr.dt_receita
FROM {ESQUEMA}.med_receita mr
WHERE mr.nr_atendimento = :nr_atendimento
  AND mr.dt_inativacao IS NULL
  AND mr.dt_liberacao IS NOT NULL
ORDER BY mr.dt_receita, mr.nr_sequencia
"""

CONSULTA_TEXTO_RECEITA = f"""
SELECT mr.ds_receita
FROM {ESQUEMA}.med_receita mr
WHERE mr.nr_sequencia = :nr_sequencia
"""

CONSULTA_ENCAMINHAMENTOS_ATENDIMENTO = f"""
SELECT
    ae.nr_sequencia,
    ae.cd_especialidade,
    ae.ds_observacao,
    ae.ds_justificativa,
    ae.cd_cid,
    ae.dt_liberacao
FROM {ESQUEMA}.atend_encaminhamento ae
WHERE ae.nr_atendimento = :nr_atendimento
  AND ae.dt_inativacao IS NULL
  AND ae.dt_liberacao IS NOT NULL
ORDER BY ae.dt_liberacao, ae.nr_sequencia
"""

CONSULTA_DESCRICAO_ESPECIALIDADE = f"""
SELECT em.ds_especialidade
FROM {ESQUEMA}.especialidade_medica em
WHERE em.cd_especialidade = :cd_especialidade
"""

CONSULTA_DESCRICAO_CID = f"""
SELECT cd.ds_doenca
FROM {ESQUEMA}.cid_doenca cd
WHERE cd.cd_doenca = :cd_cid
"""

CONSULTA_PEDIDOS_EXAME_ATENDIMENTO = f"""
SELECT pe.nr_sequencia
FROM {ESQUEMA}.pedido_exame_externo pe
WHERE pe.nr_atendimento = :nr_atendimento
  AND pe.dt_inativacao IS NULL
  AND pe.dt_liberacao IS NOT NULL
ORDER BY pe.dt_liberacao, pe.nr_sequencia
"""

CONSULTA_ITENS_PEDIDO_EXAME = f"""
SELECT
    i.nr_sequencia,
    i.cd_procedimento,
    i.ie_origem_proced,
    i.ie_lado,
    i.qt_exame,
    i.nr_seq_apresent,
    i.ds_exame_sem_cad,
    p.ds_procedimento
FROM {ESQUEMA}.pedido_exame_externo_item i
LEFT JOIN {ESQUEMA}.procedimento p
    ON p.cd_procedimento = i.cd_procedimento
   AND p.ie_origem_proced = i.ie_origem_proced
WHERE i.nr_seq_pedido = :nr_seq_pedido
ORDER BY i.nr_seq_apresent, i.nr_sequencia
"""
