INSERT_PACIENTE = """
INSERT INTO pacientes_agendamento_consultas (
    nr_sequencia,
    nm_paciente,
    dt_nascimento,
    ds_idade,
    nr_cns,
    ie_sexo,
    nr_telefone,
    nr_telefone_celular,
    ds_data,
    ds_hora,
    dt_atendimento
)
VALUES (
    (SELECT COALESCE(MAX(nr_sequencia), 0) + 1 FROM pacientes_agendamento_consultas),
    %s,
    %s,
    %s,
    %s,
    %s,
    %s,
    %s,
    %s,
    %s,
    %s
)
"""
