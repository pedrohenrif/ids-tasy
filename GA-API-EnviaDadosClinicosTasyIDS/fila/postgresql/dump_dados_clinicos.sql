-- Dump do banco auxiliar para a VM do cliente.
-- Banco exclusivo deste processo: dados_clinicos_tasy_ids.
-- Não usar o banco da agenda, policlinica_tasy_ids.
--
-- Na VM, conectado como postgres:
--   CREATE DATABASE dados_clinicos_tasy_ids;
-- Depois conecte nesse banco e execute o restante deste arquivo.
-- O comando "python main.py fila" aplica estas mesmas tabelas
-- quando o credenciais.ini já aponta para o banco.
--
-- Cada médico entra com o código de ATENDIMENTO_PACIENTE.CD_MEDICO_RESP.
-- nr_ordem define a sequência: o menor número é gravado primeiro no IDS.
--
-- INSERT INTO medicos_ids (
--     cd_medico, nm_medico, ds_usuario_ids, ds_senha_ids, nr_ordem
-- ) VALUES (
--     'codigo_tasy', 'Nome do médico', 'usuario_ids', 'senha_ids', 1
-- );

CREATE TABLE IF NOT EXISTS dados_clinicos_integracao (
    id BIGSERIAL PRIMARY KEY,
    cd_chave_origem VARCHAR(120),
    nm_paciente VARCHAR(255) NOT NULL,
    dt_nascimento DATE,
    dt_atendimento DATE,
    ds_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    ie_status VARCHAR(30) NOT NULL DEFAULT 'extraido',
    ds_erro TEXT,
    dt_extracao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dt_atualizacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_dados_clinicos_chave
    ON dados_clinicos_integracao (cd_chave_origem)
    WHERE cd_chave_origem IS NOT NULL AND cd_chave_origem <> '';

CREATE INDEX IF NOT EXISTS ix_dados_clinicos_status
    ON dados_clinicos_integracao (ie_status);

ALTER TABLE dados_clinicos_integracao
    ADD COLUMN IF NOT EXISTS cd_medico VARCHAR(30);

ALTER TABLE dados_clinicos_integracao
    ADD COLUMN IF NOT EXISTS nm_medico VARCHAR(255);

CREATE INDEX IF NOT EXISTS ix_dados_clinicos_medico
    ON dados_clinicos_integracao (cd_medico);

CREATE TABLE IF NOT EXISTS medicos_ids (
    id BIGSERIAL PRIMARY KEY,
    cd_medico VARCHAR(30) NOT NULL,
    nm_medico VARCHAR(255) NOT NULL,
    ds_usuario_ids VARCHAR(60) NOT NULL,
    ds_senha_ids VARCHAR(120) NOT NULL,
    nr_ordem INTEGER NOT NULL DEFAULT 0,
    ie_ativo BOOLEAN NOT NULL DEFAULT TRUE,
    dt_atualizacao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_medicos_ids_codigo
    ON medicos_ids (cd_medico);

COMMENT ON TABLE dados_clinicos_integracao IS
$$Fila deste processo. Banco exclusivo, separado da agenda de consultas.$$;

COMMENT ON COLUMN dados_clinicos_integracao.cd_chave_origem IS
$$Identificador do atendimento no Tasy.$$;

COMMENT ON COLUMN dados_clinicos_integracao.ds_payload IS
$$Conduta, prescrições e encaminhamentos já normalizados.$$;

COMMENT ON COLUMN dados_clinicos_integracao.cd_medico IS
$$CD_MEDICO_RESP do atendimento no Tasy. Liga o item ao acesso desse médico no IDS.$$;

COMMENT ON TABLE medicos_ids IS
$$Acesso de cada médico no IDS. A gravação entra com esse usuário e conclui os pacientes dele antes do próximo.$$;

COMMENT ON COLUMN medicos_ids.cd_medico IS
$$Mesmo código de CD_MEDICO_RESP em ATENDIMENTO_PACIENTE.$$;

COMMENT ON COLUMN medicos_ids.nr_ordem IS
$$Sequência da gravação no IDS. O menor número entra primeiro.$$;

COMMENT ON COLUMN medicos_ids.ds_usuario_ids IS
$$Usuário do médico no IDS. A senha fica em DS_SENHA_IDS.$$;

CREATE TABLE IF NOT EXISTS logs_execucao (
    id BIGSERIAL PRIMARY KEY,
    cd_processo VARCHAR(20) NOT NULL,
    ds_comando VARCHAR(40) NOT NULL,
    ds_versao VARCHAR(20),
    dt_inicio TIMESTAMP NOT NULL,
    dt_fim TIMESTAMP,
    nr_duracao_segundos NUMERIC(12, 2),
    ie_status VARCHAR(20) NOT NULL,
    ds_arquivo VARCHAR(500),
    ds_erro TEXT
);

CREATE INDEX IF NOT EXISTS ix_logs_execucao_inicio
    ON logs_execucao (dt_inicio);

COMMENT ON TABLE logs_execucao IS
$$Registro de cada execução. O arquivo em Logs guarda o detalhe. Esta tabela não guarda texto clínico.$$;
