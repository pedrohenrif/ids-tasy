# Gravação do dia

Percorre a fila de um médico por vez, na ordem de `nr_ordem`. Não use este comando para o primeiro teste na VM. Esse teste é o [01-teste-unico.md](01-teste-unico.md).

```text
.\venv\Scripts\python.exe main.py consumir
```

A execução agrupa os itens pendentes pelo médico do atendimento. Entra no IDS com o usuário daquele médico, percorre os pacientes dele e só então passa para o próximo.

Esta sessão ainda não grava a consulta. No primeiro paciente, a gravação do dia inteiro é recusada e o item permanece na fila. O relatório e o log registram essa parada.

Os exames não entram nesta sessão. Depois que a parte clínica de todos os pacientes terminar, a fase seguinte é [10-exames.md](10-exames.md).

Médico sem cadastro, inativo ou com falha de login não abre o IDS. Os pacientes dele ficam com erro e a sequência segue para o próximo médico.
