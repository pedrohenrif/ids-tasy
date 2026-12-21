# Portal e ciclo

O ciclo lê o Tasy de 10 em 10 minutos e guarda na fila só os atendimentos dos médicos ativos. Ele não abre o IDS.

```text
.\venv\Scripts\python.exe main.py ciclo
```

Na VM:

```bash
./venv/bin/python main.py ciclo
```

O portal fica na rede da VM, na porta 8080:

```bash
./venv/bin/python main.py portal
```

O acesso está na seção `portal` do `credenciais.ini`. Pelo navegador de outro computador da rede, use o IP da VM e a porta 8080.

No portal dá para:

- ver os pacientes da fila, com situação, médico e o horário em que foram integrados
- filtrar por nome, atendimento, médico, situação e datas
- abrir a seta do paciente e ver a fila, a nota, a receita e o encaminhamento
- consultar os logs das execuções
- cadastrar um médico, com o código do Tasy, o usuário e a senha do IDS
- ativar ou desativar o médico
- extrair agora
- integrar um paciente pelo número do atendimento

A integração de um paciente é o teste inicial. A gravação do dia inteiro continua bloqueada.

O cadastro inicial do médico de oncologia sai de `seed_medicos.ini`, que não entra no Git:

```text
.\venv\Scripts\python.exe main.py semear
```

Se o código do Tasy estiver vazio, o seed busca o médico pelo nome. Sem médico ativo com acesso ao IDS, a extração não lê o Tasy.
