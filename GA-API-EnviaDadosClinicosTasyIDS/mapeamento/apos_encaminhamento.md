# Depois do encaminhamento

Prints de 09/11/2026, atendimento da Genair Lucia Valdomeri Marcon, profissional 4028 Pedro Goulart Berro, unidade 309. O vídeo desse dia mostra o final da tela de regulação. `mapear` não grava. `gravar_consulta` grava esta sequência no paciente autorizado.

A ordem é Dados Clínicos, Saída do Atendimento e Encaminhamento. O que segue começa no Gravar e Fechar do CID e do encaminhamento.

## Passo 1 — Saída do Atendimento

Popup do CID, antes do encaminhamento:

- CID: `Z000 - EXAME MEDICO GERAL`
- Tipo da CID: `Principal`
- Situação: `Não Informado`
- Avaliado: marcado
- Data de início, data de finalização e Observações ficam vazias

O botão desta fase, quando for gravar, é **Gravar e Fechar**.

## Passo 2 — Gravar o encaminhamento

Popup Encaminhamento:

- Especialidade: `18 - MEDICO CARDIOLOGISTA`
- CID do popup permanece em `DIGITE O FILTRO DE PESQUISA`
- Urgência desmarcada
- Retorno e Dias desmarcados. O prazo não vai nessa caixa. Ele vai no texto da Conduta Adot.
- Priorização fica em `Selecione`
- Conduta Adot.: exame pedido e o prazo de retorno. No exemplo da Genair: `SOLICITO NOVO ECOTT` e `RETORNO EM 1 ANO`. No Semildo: `SOLICITO ECOTT` e `RETORNO EM 6 MESES`

O botão é **Gravar e Fechar**.

## Passo 3 — Lista de espera

Confirmação por cima do mesmo popup:

`A Especialidade informada está configurada para lista de espera. Deseja adicionar o usuário na lista de espera?`

Botões: **Sim** e Não. O ponteiro está em Sim.

## Passo 4 — Tela para finalizar

A Liliane marcou este print como a tela que abre para finalizar. É a aba Solicitações e regulação das listas de espera (Solicitante), Novo registro. O atendimento continua aberto na outra aba.

O topo já vem preenchido. No exemplo de 09/11/2026:

- Opção `Consulta`, não Procedimento
- Unidade `309 - INSTITUTO POLICLINICA DE PATO BRANCO - IPPB (HABILITAÇÕES E ACESSO)`
- Profissional solicitante `4028 - PEDRO GOULART BERRO`
- Motivo `14 - Retorno Média/Alta Complexidade`
- Especialidade `18 - MEDICO CARDIOLOGISTA`
- Profissional de atendimento `Qualquer`
- Protocolo vazio

## Passo 5 — Justificativa e observação

O vídeo mostra o restante dessa mesma página, abaixo do que o print alcança.

- Justificativa: a solicitação do exame e o retorno
- Observação: a mesma informação da justificativa
- Em seguida, gravar

No Semildo, os dois campos recebem:

```
SOLICITO ECOTT
RETORNO EM 6 MESES
```

O bloco Solicitante, nova etapa, no exemplo anterior já vinha preenchido:

- Situação: Solicitado
- Condição da lista: `1 - AGUARDANDO REGU...`
- Prioridade: alta quando o retorno é de cerca de 2 semanas a 1 mês. Retorno de 1 ano fica `3 - PRIORIDADE BAIXA`. O Semildo volta em 6 meses, fora dessa faixa curta, então também fica prioridade baixa
- Nível: 3
- Histórico: Etapa inicial, origem Encaminhamento PEP

Botões desse bloco: Cancelar e **Incluir**. O ponteiro está em Incluir.

## Passo 6 — Documentos da lista

Aviso verde: registro incluído com sucesso. No exemplo, registro 890723.

Popup Documentos da lista de espera:

- Caixa `Solicitação de Lista de Espera de Consultas`, desmarcada
- Botões: **Fechar** e Visualizar

O clique é Fechar. Visualizar e a caixa ficam sem uso.

## Passo 7 — Volta ao atendimento

A aba de Atendimento de Consultas continua aberta em Encaminham. A grade mostra a linha nova: especialidade 18 e a conduta adotada. Aí clicam no **Gravar** do rodapé do atendimento. A tela mostra `Gravando...`.

## Passo 8 — Imprimir documentos

Popup Imprimir Documentos, depois desse Gravar. No início não imprime nada.

Documentos da lista:

- Ficha de Atendimento — Não
- Guia de Referência e Contra Referência — Sim, já marcada
- Atestado - Gestantes — Não
- DENGUE E FEBRE DE CHIKUNGUNYA — Não
- Termo de Declaração — Não
- Termo de Consentimento Livre e Esclareci. — Não
- Declaração de Comparecimento - UPA — Não
- Referência Hospitalar — Não

Botões: Marcar Todos, Desmarcar Todos, Imprimir Selecionados e **Sair**. O clique desta fase é Sair.

## O que o código faz

`mapear` continua fechando os popups em Fechar, sem gravar.

`NavegadorAbasIds.gravar_consulta` percorre esta sequência no paciente autorizado: preenche a anamnese, grava o CID, grava o encaminhamento, confirma a lista de espera, preenche justificativa, observação e prioridade baixa, inclui a regulação, fecha os documentos e grava o atendimento. No popup de impressão o clique é Sair. Imprimir Selecionados não é clicado. A receita continua fora desta gravação.
