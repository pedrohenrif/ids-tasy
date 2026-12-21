INSERT_EVOLUCAO = """
INSERT INTO dados_clinicos_integracao (
    cd_chave_origem,
    nm_paciente,
    dt_nascimento,
    dt_atendimento,
    ds_payload,
    ie_status,
    cd_medico,
    nm_medico
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

SELECT_POR_CHAVE = """
SELECT id, ie_status
FROM dados_clinicos_integracao
WHERE cd_chave_origem = %s
"""

UPDATE_PAYLOAD = """
UPDATE dados_clinicos_integracao
SET nm_paciente = %s,
    dt_nascimento = %s,
    dt_atendimento = %s,
    ds_payload = %s,
    ie_status = %s,
    cd_medico = %s,
    nm_medico = %s,
    ds_erro = NULL,
    dt_atualizacao = CURRENT_TIMESTAMP
WHERE cd_chave_origem = %s
"""

SELECT_PENDENTES = """
SELECT
    id,
    cd_chave_origem,
    nm_paciente,
    dt_nascimento,
    dt_atendimento,
    ds_payload,
    cd_medico,
    nm_medico
FROM dados_clinicos_integracao
WHERE ie_status = ANY(%s)
ORDER BY id
"""

SELECT_MEDICOS = """
SELECT
    cd_medico,
    nm_medico,
    ds_usuario_ids,
    ds_senha_ids,
    nr_ordem,
    ie_ativo
FROM medicos_ids
ORDER BY nr_ordem, nm_medico, cd_medico
"""

SELECT_MEDICOS_PORTAL = """
SELECT
    cd_medico,
    nm_medico,
    ds_usuario_ids,
    nr_ordem,
    ie_ativo,
    dt_atualizacao
FROM medicos_ids
ORDER BY nr_ordem, nm_medico, cd_medico
"""

SELECT_MEDICO = """
SELECT
    cd_medico,
    nm_medico,
    ds_usuario_ids,
    ds_senha_ids,
    nr_ordem,
    ie_ativo
FROM medicos_ids
WHERE cd_medico = %s
"""

UPSERT_MEDICO = """
INSERT INTO medicos_ids (
    cd_medico,
    nm_medico,
    ds_usuario_ids,
    ds_senha_ids,
    nr_ordem,
    ie_ativo,
    dt_atualizacao
) VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
ON CONFLICT (cd_medico) DO UPDATE SET
    nm_medico = EXCLUDED.nm_medico,
    ds_usuario_ids = EXCLUDED.ds_usuario_ids,
    ds_senha_ids = EXCLUDED.ds_senha_ids,
    nr_ordem = EXCLUDED.nr_ordem,
    ie_ativo = EXCLUDED.ie_ativo,
    dt_atualizacao = CURRENT_TIMESTAMP
"""

UPDATE_MEDICO_ATIVO = """
UPDATE medicos_ids
SET ie_ativo = %s,
    dt_atualizacao = CURRENT_TIMESTAMP
WHERE cd_medico = %s
"""

SELECT_FILA_PORTAL = """
SELECT
    id,
    cd_chave_origem,
    nm_paciente,
    dt_nascimento,
    dt_atendimento,
    ie_status,
    ds_erro,
    cd_medico,
    nm_medico,
    dt_extracao,
    dt_atualizacao,
    ds_payload
FROM dados_clinicos_integracao
"""

SELECT_RESUMO_FILA = """
SELECT ie_status, COUNT(*)
FROM dados_clinicos_integracao
GROUP BY ie_status
"""

SELECT_MEDICOS_DA_FILA = """
SELECT DISTINCT cd_medico, nm_medico
FROM dados_clinicos_integracao
WHERE cd_medico IS NOT NULL AND cd_medico <> ''
ORDER BY nm_medico, cd_medico
"""

SELECT_LOGS_PORTAL = """
SELECT
    id,
    cd_processo,
    ds_comando,
    ds_versao,
    dt_inicio,
    dt_fim,
    nr_duracao_segundos,
    ie_status,
    ds_arquivo,
    ds_erro
FROM logs_execucao
"""

INSERT_LOG = """
INSERT INTO logs_execucao (
    cd_processo,
    ds_comando,
    ds_versao,
    dt_inicio,
    dt_fim,
    nr_duracao_segundos,
    ie_status,
    ds_arquivo,
    ds_erro
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

DELETE_LOGS_ANTIGOS = """
DELETE FROM logs_execucao
WHERE dt_inicio < %s
"""

UPDATE_STATUS = """
UPDATE dados_clinicos_integracao
SET ie_status = %s,
    ds_erro = %s,
    dt_atualizacao = CURRENT_TIMESTAMP
WHERE id = %s
"""
