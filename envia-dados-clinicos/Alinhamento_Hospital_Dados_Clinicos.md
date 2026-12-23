# Alinhamento com o hospital — dados clínicos Tasy para IDS

Escopo: condutas/anamnese, prescrições, encaminhamentos e solicitação externa de exames ou procedimentos. Cardiologia.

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
- `DS_OBSERVACAO` — texto usado no encaminhamento
- `DS_JUSTIFICATIVA` — entra só quando a observação está vazia
- `CD_CID` — código do CID
- `DT_LIBERACAO` — precisa estar preenchida
- `DT_INATIVACAO` — preenchida, o encaminhamento fica de fora

### PEDIDO_EXAME_EXTERNO

Cabeçalho da solicitação externa de exames/procedimentos. Uma solicitação pode ter vários exames. A extração usa o vínculo com o atendimento e a liberação. Os demais campos ficam mapeados e não entram no conteúdo lido.

Campos usados:

- `NR_SEQUENCIA` — identificador da solicitação
- `NR_ATENDIMENTO` — atendimento de origem
- `DT_LIBERACAO` — precisa estar preenchida
- `DT_INATIVACAO` — preenchida, a solicitação fica de fora

Campos vistos e ainda não usados:

- `CD_PESSOA_FISICA` — paciente
- `CD_PROFISSIONAL` — profissional solicitante
- `DT_SOLICITACAO` — data da solicitação
- `DS_DADOS_CLINICOS` — texto da tela, no exemplo `Solicitação de Exames`
- `DS_DIAGNOSTICO_CID` e `DS_CID` — diagnóstico informado na solicitação
- `CD_DOENCA` — código do diagnóstico
- `DS_EXAME_ANT` — exame anterior
- `DS_JUSTIFICATIVA` — justificativa
- `DS_SOLICITACAO` — texto longo da solicitação
- `IE_SITUACAO` — situação do registro
- `CD_ESTABELECIMENTO` — estabelecimento

### PEDIDO_EXAME_EXTERNO_ITEM

Exames da solicitação. Cada linha é um exame. O mesmo `NR_SEQ_PEDIDO` pode ter mais de um item.

- `NR_SEQUENCIA` — identificador do item
- `NR_SEQ_PEDIDO` — solicitação, igual a `PEDIDO_EXAME_EXTERNO.NR_SEQUENCIA`
- `CD_PROCEDIMENTO` — código do exame ou procedimento
- `IE_ORIGEM_PROCED` — origem do código, usada junto com `CD_PROCEDIMENTO` para ler a descrição
- `IE_LADO` — lado do procedimento
- `QT_EXAME` — quantidade
- `NR_SEQ_APRESENT` — ordem do exame na solicitação
- `DS_EXAME_SEM_CAD` — descrição quando o exame não tem cadastro
- `DT_LIBERACAO` — liberação do item, quando preenchida

A descrição sai de `PROCEDIMENTO.DS_PROCEDIMENTO`, ligada por `CD_PROCEDIMENTO` e `IE_ORIGEM_PROCED`.

`IE_LADO` usa o domínio 1372, Lado do procedimento:

- `A` — Bilateral (Ambos)
- `D` — Direito
- `E` — Esquerdo
- `I` — Inferior
- `S` — Superior
- `N` — Não se aplica

O campo pode vir vazio. Bilateral é o valor `A`.

## Ligações

- `EVOLUCAO_PACIENTE.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `MED_RECEITA.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `ATEND_ENCAMINHAMENTO.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `PEDIDO_EXAME_EXTERNO.NR_ATENDIMENTO` = `ATENDIMENTO_PACIENTE.NR_ATENDIMENTO`
- `PEDIDO_EXAME_EXTERNO_ITEM.NR_SEQ_PEDIDO` = `PEDIDO_EXAME_EXTERNO.NR_SEQUENCIA`
- `ATENDIMENTO_PACIENTE.CD_PESSOA_FISICA` = `PESSOA_FISICA.CD_PESSOA_FISICA`
- `ATEND_ENCAMINHAMENTO.CD_ESPECIALIDADE` aponta para `ESPECIALIDADE_MEDICA`
- `ATEND_ENCAMINHAMENTO.CD_CID` aponta para `CID_DOENCA`
- `PEDIDO_EXAME_EXTERNO_ITEM.CD_PROCEDIMENTO` e `IE_ORIGEM_PROCED` apontam para `PROCEDIMENTO`

`DS_EVOLUCAO` e `DS_RECEITA` são do tipo LONG. Cada texto é lido em uma consulta separada.

## Regras de leitura

- O dia é `DT_ALTA` em `ATENDIMENTO_PACIENTE`.
- Só registro liberado: `DT_LIBERACAO` preenchida.
- Só registro ativo: `DT_INATIVACAO` vazia.
- O atendimento entra na fila quando a alta é do dia e existe pelo menos um desses conteúdos: nota, receita, encaminhamento ou solicitação de exame.
- Várias notas do mesmo atendimento viram um texto de conduta, na ordem da data.
- Várias receitas e vários encaminhamentos do mesmo atendimento vão juntos no mesmo item da fila.
- Uma solicitação liberada pode trazer vários exames. Cada item entra com o código, a descrição e o lado.

## O que segue para o IDS

- Nome e data de nascimento, para localizar o paciente.
- Conduta, no campo de anamnese.
- Prescrição.
- Encaminhamento: especialidade, observação ou justificativa, e CID.
- Exames da solicitação externa: código, descrição e lado, inclusive se é bilateral.
- Fila do SUS, quando a regra existir. Hoje nenhum campo define isso sozinho.

## Campos vistos e ainda não usados

`ATEND_ENCAMINHAMENTO`:

- `DS_RESUMO_CLINICO` — o conteúdo do encaminhamento sai da observação e, se ela estiver vazia, da justificativa.
- `CD_CIAP` e `CD_DOENCA` — o CID usado é `CD_CID`.
- `IE_SITUACAO` — a inativação já é lida por `DT_INATIVACAO`.
- `IE_TIPO_ENCAMINHAMENTO`, `IE_GERAR_PENDENCIA` e `CD_ESTAB_DESTINO` — candidatos a indicar a fila do SUS. Falta o significado de cada valor.

## Confirmar com o hospital

- `NR_ATENDIMENTO` em evolução, receita e encaminhamento é a chave do atendimento.
- `DT_ENTRADA` em `ATENDIMENTO_PACIENTE` é a data do atendimento.
- `NM_PESSOA_FISICA` e `DT_NASCIMENTO` em `PESSOA_FISICA` são o nome e o nascimento.
- `DT_ALTA` em `ATENDIMENTO_PACIENTE` é a finalização do atendimento. Sem essa data no dia, o atendimento não entra.
- Liberar a evolução, a receita, o encaminhamento e a solicitação de exames faz parte da rotina do médico. Sem `DT_LIBERACAO`, o registro não entra.
- Os exames pedidos ficam em `PEDIDO_EXAME_EXTERNO_ITEM`. `CD_PROCEDIMENTO` é o exame e `IE_LADO` diz se é bilateral.
- O nome da especialidade é lido de `ESPECIALIDADE_MEDICA.DS_ESPECIALIDADE`. Se a coluna não existir no catálogo, a fila guarda o código.
- A descrição do CID é lida de `CID_DOENCA.DS_DOENCA`, ligada por `CD_DOENCA`. Se a coluna não existir, a fila guarda o código.
- Qual valor indica que o encaminhamento vai para a fila do SUS.
- Se a extração deve ficar restrita à cardiologia e, se sim, qual `CD_ESPECIALIDADE` ou setor.
- Como registrar no Tasy, depois da gravação no IDS, que a integração terminou: atualização no Oracle ou ação na tela. A leitura da finalização já usa `DT_ALTA`.
- Em qual tela do IDS a busca por nome e data de nascimento é feita.
- Em qual tela do IDS a prescrição é lançada.
