# Extração do dia

Lê no Tasy os atendimentos com alta no dia e guarda cada um na fila. Não abre o IDS.

```text
.\venv\Scripts\python.exe main.py extrair
```

Entra na fila o atendimento que tem nota, receita ou encaminhamento liberado, e cujo médico responsável está ativo em `medicos_ids` com usuário e senha do IDS. O código do médico (`CD_MEDICO_RESP`) fica gravado junto com o item.

Sem médico ativo, a extração não lê o Tasy. O ciclo de 10 minutos usa esta mesma regra: [09-portal-e-ciclo.md](09-portal-e-ciclo.md).

Rodar de novo no mesmo dia atualiza o item que ainda está na fila. O atendimento que já está em gravação, gravado no IDS ou finalizado não é substituído.

Ao terminar, a execução envia o relatório por e-mail e registra a linha em `logs_execucao`.

A gravação no IDS é outra sessão: [03-gravacao-do-dia.md](03-gravacao-do-dia.md). Para testar um atendimento só, use [01-teste-unico.md](01-teste-unico.md).
