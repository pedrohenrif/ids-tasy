# Cadastro dos exames

Os exames ficam numa segunda fase da fila. A gravação clínica termina primeiro, para todos os pacientes. Só depois o IDS troca para a Central de Agendamentos e Regulação, uma vez, e percorre os exames.

```text
.\venv\Scripts\python.exe main.py exames
```

O item chega nesta fase quando a gravação clínica terminou e a fila tem exame liberado. A situação fica `exames`.

A execução entra no IDS com o usuário 1779, abre a Central de Agendamentos e Regulação uma vez e lê os exames de cada atendimento pendente. O Gravar de Agendamentos e autorizações ainda não é acionado. O item permanece em `exames`.

Esse usuário ainda não tem o programa Agendamentos e Autorizações. Enquanto o hospital não liberar, a fase para e os itens continuam aguardando os exames.
