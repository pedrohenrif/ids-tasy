# Conferência

Estes comandos conferem acesso e tela. Nenhum grava a consulta no IDS.

```text
.\venv\Scripts\python.exe main.py status
.\venv\Scripts\python.exe main.py login
.\venv\Scripts\python.exe main.py fila
.\venv\Scripts\python.exe main.py localizar
.\venv\Scripts\python.exe main.py localizar "Nome do Paciente"
.\venv\Scripts\python.exe main.py mapear "Nome do Paciente" 24/11/2026
```

`status` mostra se as seções do `credenciais.ini` estão preenchidas.

`login` abre o Chrome, entra no IDS com o usuário da seção `ids` e fecha. Não usa o cadastro de médicos.

`fila` cria ou confere as tabelas do banco auxiliar.

`localizar` abre a lista de atendimentos de hoje. Com o nome, abre esse paciente. Sem o nome, só lista quem está visível.

`mapear` abre o paciente e percorre Dados clínicos, Saída e Encaminhamento. A data é opcional; sem ela, usa hoje. As janelas fecham sem gravar.
