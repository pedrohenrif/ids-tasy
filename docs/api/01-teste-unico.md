# Teste de um paciente

Use esta sessão na VM antes de agendar o dia inteiro. Ela extrai um atendimento no Tasy e grava só esse atendimento no IDS.

```text
.\venv\Scripts\python.exe main.py paciente 3103290
.\venv\Scripts\python.exe main.py paciente "Nome do Paciente" 24/11/2026
```

O número é o `NR_ATENDIMENTO` do Tasy. A busca pelo número não depende da data.

O nome precisa ser o nome completo, igual ao cadastro. A data é a data da alta, no formato `dd/mm/aaaa`. Sem a data, a busca usa o dia de hoje.

## O que a execução faz

1. Lê no Tasy só esse atendimento: nota clínica, receita, encaminhamento e solicitação de exame liberados.
2. Guarda o item na fila, com o código do médico responsável.
3. Entra no IDS com o usuário desse médico, cadastrado em `medicos_ids`.
4. Grava a nota em Dados clínicos, no campo Anamnese e HDA. A receita vai junto com a nota.
5. Se existir encaminhamento liberado, grava em Conduta Adot. o texto da observação. Se a observação estiver vazia, usa a justificativa.
6. Se existir exame liberado, o item passa para a fase de exames. O cadastro no IDS fica para `main.py exames`, depois da parte clínica.
7. Envia o relatório por e-mail e registra a execução em `logs_execucao`.

## Quando ela para sem gravar

- Nenhum atendimento encontrado para o nome ou o número.
- O atendimento existe, mas não tem nota, receita, encaminhamento nem exame liberado.
- O nome encontra mais de um atendimento na data. A execução lista os números e não grava nenhum. Rode de novo com o número.
- O atendimento já foi integrado. A gravação não se repete.
- O médico não está em `medicos_ids`, está inativo ou o login no IDS falha.

A especialidade gravada no encaminhamento deste teste continua `18 - MEDICO CARDIOLOGISTA`.
