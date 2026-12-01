UPDATE_DATA_HORA_PACIENTE = """
UPDATE pacientes_agendamento_consultas
SET ds_data = %s,
    ds_hora = %s
WHERE nm_paciente = %s
  AND dt_atendimento = %s
  AND COALESCE(nr_cns, '') = COALESCE(%s, '')
  AND (
        ds_data IS NULL OR btrim(ds_data) = ''
        OR ds_hora IS NULL OR btrim(ds_hora) = ''
      )
"""
