# envia-dados-clinicos

Os comandos abaixo rodam na pasta `envia-dados-clinicos`, com o Python do ambiente:

```text
.\venv\Scripts\python.exe main.py <comando>
```

Cada sessão está em um arquivo.

| Sessão | Arquivo | O que faz |
| --- | --- | --- |
| Teste de um paciente | [01-teste-unico.md](01-teste-unico.md) | Extrai e grava só o atendimento escolhido. É o teste da VM antes do agendamento. |
| Extração do dia | [02-extracao-do-dia.md](02-extracao-do-dia.md) | Lê todos os atendimentos com alta no dia e guarda na fila. |
| Gravação do dia | [03-gravacao-do-dia.md](03-gravacao-do-dia.md) | Percorre a fila por médico. Ainda não grava o dia inteiro. |
| Exames | [10-exames.md](10-exames.md) | Segunda fase, depois da gravação clínica. Abre o módulo de exames uma vez. |
| Médicos | [04-medicos.md](04-medicos.md) | Cadastro do acesso de cada médico no IDS e a ordem da gravação. |
| Portal e ciclo | [09-portal-e-ciclo.md](09-portal-e-ciclo.md) | Extração a cada 10 minutos, site em `site-dados-clinicos` e integração de um paciente. |
| Logs | [05-logs.md](05-logs.md) | Registro de cada execução e a limpeza depois de 30 dias. |
| Preparação da VM | [06-preparacao-da-vm.md](06-preparacao-da-vm.md) | Banco, credenciais, relatório e o arquivo para subir o banco. |
| Instalação no Ubuntu | [08-instalacao-ubuntu.md](08-instalacao-ubuntu.md) | Script que instala Python, PostgreSQL, Chrome e os dois ambientes na VM. |
| Conferência | [07-conferencia.md](07-conferencia.md) | Status, login, fila, localizar e mapear. Nenhum desses grava a consulta. |

O guia para os médicos preencherem o Tasy continua em `docs/Preenchimento no Tasy para o IDS.docx`. Ele não descreve estes comandos.
