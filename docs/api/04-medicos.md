# Médicos

Cada médico usa o próprio usuário do IDS. O código da tabela é o mesmo `CD_MEDICO_RESP` do atendimento no Tasy.

A extração guarda esse código no item da fila. A gravação busca o usuário e a senha aqui e conclui os pacientes daquele médico antes de abrir o próximo.

```sql
INSERT INTO medicos_ids (
    cd_medico, nm_medico, ds_usuario_ids, ds_senha_ids, nr_ordem
) VALUES (
    'codigo_tasy', 'Nome do médico', 'usuario_ids', 'senha_ids', 1
);
```

`nr_ordem` define a sequência. O menor número entra primeiro. `ie_ativo` vem verdadeiro. Para tirar um médico da sequência sem apagar o cadastro, grave `ie_ativo` como falso.

Sem esta linha, o atendimento desse médico não entra no IDS. O teste único e a gravação do dia registram o erro e seguem.
