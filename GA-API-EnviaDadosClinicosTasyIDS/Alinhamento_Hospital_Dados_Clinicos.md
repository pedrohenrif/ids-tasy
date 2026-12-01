# Alinhamento com o hospital — dados clínicos Tasy para IDS

Escopo: condutas/anamnese, prescrições e encaminhamentos de exames ou procedimentos. Cardiologia.

A agenda de consultas é outro processo. Este documento não trata da importação da agenda do IDS para o Tasy.

## Fluxo

- O extrator consulta o Oracle do Tasy, de tempos em tempos, e encerra.
- Entra na fila o atendimento cuja `DT_ALTA` é do dia. A evolução, a receita e o encaminhamento são o conteúdo desse atendimento.
- A fila fica em um PostgreSQL exclusivo deste processo (`dados_clinicos_tasy_ids`).
- O Selenium consome a fila e grava no IDS.
- A busca do paciente no IDS filtra a data do atendimento e percorre a lista pelo nome. O duplo clique abre o paciente.
- A chave da fila é o `NR_ATENDIMENTO`. Rodar de novo no mesmo dia atualiza o item, sem duplicar.
- O fechamento lido no Tasy é `DT_ALTA`. A gravação de volta no Tasy, depois do IDS, continua indefinida.

## Tabelas e campos usados

### PESSOA_FISICA

Paciente. Liga pelas outras tabelas em `CD_PESSOA_FISICA`.

- `NM_PESSOA_FISICA` — nome
- `DT_NASCIMENTO` — data de nascimento

### ATENDIMENTO_PACIENTE

Atendimento. Liga evolução, receita e encaminhamento.

- `NR_ATENDIMENTO` — chave do atendimento
- `DT_ENTRADA` — data do atendimento
- `DT_ALTA` — data de finalização; define se o atendimento é do dia
- `CD_PESSOA_FISICA` — paciente
- `CD_MEDICO_RESP` — médico responsável

### EVOLUCAO_PACIENTE

Nota clínica. O texto vai para a anamnese no IDS.

- `CD_EVOLUCAO` — identificador da nota
- `NR_ATENDIMENTO` — atendimento
- `DT_EVOLUCAO` — data da nota
- `DS_EVOLUCAO` — texto da conduta
- `CD_ESPECIALIDADE` — especialidade da nota
- `DT_LIBERACAO` — precisa estar preenchida
- `DT_INATIVACAO` — preenchida, a nota fica de fora

### MED_RECEITA

Prescrição.

- `NR_SEQUENCIA` — identificador da receita
- `NR_ATENDIMENTO` — atendimento
- `DT_RECEITA` — data da receita
- `DS_RECEITA` — texto da prescrição
- `CD_PESSOA_FISICA` — paciente
- `CD_MEDICO` — médico
- `DT_LIBERACAO` — precisa estar preenchida
- `DT_INATIVACAO` — preenchida, a receita fica de fora

### ATEND_ENCAMINHAMENTO

Encaminhamento de exame ou procedimento. No PEP o médico informa especialidade e justificativa. Receita não carrega mais esse conteúdo.

- `NR_SEQUENCIA` — identificador do encaminhamento
- `NR_ATENDIMENTO` — atendimento de origem
- `CD_PESSOA_FISICA` — paciente
- `CD_ESPECIALIDADE` — código da especialidade
- `DS_JUSTIFICATIVA` — texto do campo Justificativa
- `CD_CID` — código do CID
- `DT_LIBERACAO` — precisa estar preenchida
- `DT_INATIVACAO` — preenchida, o encaminhamento fica de fora

## Ligações

- `EVOLUCAO_PACIENTE.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `MED_RECEITA.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `ATEND_ENCAMINHAMENTO.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `ATENDIMENTO_PACIENTE.CD_PESSOA_FISICA` = `PESSOA_FISICA.CD_PESSOA_FISICA`
- `ATEND_ENCAMINHAMENTO.CD_ESPECIALIDADE` aponta para `ESPECIALIDADE_MEDICA`
- `ATEND_ENCAMINHAMENTO.CD_CID` aponta para `CID_DOENCA`

`DS_EVOLUCAO` e `DS_RECEITA` são do tipo LONG. Cada texto é lido em uma consulta separada.

## Regras de leitura

- O dia é `DT_ALTA` em `ATENDIMENTO_PACIENTE`.
- Só registro liberado: `DT_LIBERACAO` preenchida.
- Só registro ativo: `DT_INATIVACAO` vazia.
- O atendimento entra na fila quando a alta é do dia e existe pelo menos um desses três conteúdos.
- Várias notas do mesmo atendimento viram um texto de conduta, na ordem da data.
- Várias receitas e vários encaminhamentos do mesmo atendimento vão juntos no mesmo item da fila.

## O que segue para o IDS

- Nome e data de nascimento, para localizar o paciente.
- Conduta, no campo de anamnese.
- Prescrição.
- Encaminhamento: especialidade, justificativa e CID.
- Fila do SUS, quando a regra existir. Hoje nenhum campo define isso sozinho.

## Campos vistos e ainda não usados

`ATEND_ENCAMINHAMENTO`:

- `DS_OBSERVACAO` e `DS_RESUMO_CLINICO` — o conteúdo combinado para o IDS é a justificativa.
- `CD_CIAP` e `CD_DOENCA` — o CID usado é `CD_CID`.
- `IE_SITUACAO` — a inativação já é lida por `DT_INATIVACAO`.
- `IE_TIPO_ENCAMINHAMENTO`, `IE_GERAR_PENDENCIA` e `CD_ESTAB_DESTINO` — candidatos a indicar a fila do SUS. Falta o significado de cada valor.

## Confirmar com o hospital

- `NR_ATENDIMENTO` em evolução, receita e encaminhamento é a chave do atendimento.
- `DT_ENTRADA` em `ATENDIMENTO_PACIENTE` é a data do atendimento.
- `NM_PESSOA_FISICA` e `DT_NASCIMENTO` em `PESSOA_FISICA` são o nome e o nascimento.
- `DT_ALTA` em `ATENDIMENTO_PACIENTE` é a finalização do atendimento. Sem essa data no dia, o atendimento não entra.
- Liberar a evolução, a receita e o encaminhamento faz parte da rotina do médico. Sem `DT_LIBERACAO`, o texto não entra.
- O nome da especialidade é lido de `ESPECIALIDADE_MEDICA.DS_ESPECIALIDADE`. Se a coluna não existir no catálogo, a fila guarda o código.
- A descrição do CID é lida de `CID_DOENCA.DS_DOENCA`, ligada por `CD_DOENCA`. Se a coluna não existir, a fila guarda o código.
- Qual valor indica que o encaminhamento vai para a fila do SUS.
- Se a extração deve ficar restrita à cardiologia e, se sim, qual `CD_ESPECIALIDADE` ou setor.
- Como registrar no Tasy, depois da gravação no IDS, que a integração terminou: atualização no Oracle ou ação na tela. A leitura da finalização já usa `DT_ALTA`.
- Em qual tela do IDS a busca por nome e data de nascimento é feita.
- Em qual tela do IDS a prescrição é lançada.
