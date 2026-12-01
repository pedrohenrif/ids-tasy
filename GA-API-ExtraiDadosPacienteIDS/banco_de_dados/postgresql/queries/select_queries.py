SELECT_PACIENTE_EXISTE = """
SELECT 1
FROM pacientes_agendamento_consultas
WHERE nm_paciente = %s
  AND dt_atendimento = %s
  AND COALESCE(nr_cns, '') = COALESCE(%s, '')
"""
