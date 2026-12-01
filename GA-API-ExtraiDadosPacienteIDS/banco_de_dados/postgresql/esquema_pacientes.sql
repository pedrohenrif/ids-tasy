CREATE TABLE IF NOT EXISTS pacientes_agendamento_consultas (
    nr_sequencia BIGINT PRIMARY KEY,
    nm_paciente VARCHAR(255),
    dt_nascimento DATE,
    ds_idade VARCHAR(50),
    nr_cns VARCHAR(30),
    ie_sexo VARCHAR(30),
    nr_telefone VARCHAR(40),
    nr_telefone_celular VARCHAR(40),
    ds_data VARCHAR(30),
    ds_hora VARCHAR(20),
    dt_atendimento DATE
);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS nm_paciente VARCHAR(255);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS dt_nascimento DATE;

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS ds_idade VARCHAR(50);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS nr_cns VARCHAR(30);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS ie_sexo VARCHAR(30);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS nr_telefone VARCHAR(40);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS nr_telefone_celular VARCHAR(40);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS ds_data VARCHAR(30);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS ds_hora VARCHAR(20);

ALTER TABLE pacientes_agendamento_consultas
    ADD COLUMN IF NOT EXISTS dt_atendimento DATE;

COMMENT ON TABLE pacientes_agendamento_consultas IS
$$Pacientes extraídos do IDS para conciliação com o agendamento no Tasy.$$;

COMMENT ON COLUMN pacientes_agendamento_consultas.ds_idade IS
$$Texto da coluna de idade no grid do IDS.$$;

COMMENT ON COLUMN pacientes_agendamento_consultas.dt_nascimento IS
$$Data calculada a partir da idade, usando a data do atendimento como referência.$$;
