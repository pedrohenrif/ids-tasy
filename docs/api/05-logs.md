# Logs

Toda execução grava duas coisas:

- um arquivo em `Logs`, com o detalhe daquela rodada
- uma linha em `logs_execucao`, com o comando, o horário, o resultado e o nome do arquivo

A tabela não guarda o texto da nota, da receita nem do encaminhamento.

A limpeza é outro programa e não entra no agendamento da extração nem da gravação:

```text
.\venv\Scripts\python.exe limpar_logs.py
```

Ele apaga arquivo de `Logs` e linha de `logs_execucao` com mais de 30 dias. A fila dos atendimentos e o cadastro dos médicos permanecem.
