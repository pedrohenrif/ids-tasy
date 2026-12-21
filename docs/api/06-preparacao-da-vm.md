# Preparação da VM

Na Ubuntu, a instalação das duas APIs está em [08-instalacao-ubuntu.md](08-instalacao-ubuntu.md). O comando é `sudo bash instalar.sh`, na raiz do repositório.

O banco desta API é `dados_clinicos_tasy_ids`. Ele fica separado do banco da agenda, `policlinica_tasy_ids`.

O `instalar.sh` cria esse banco e executa `fila/postgresql/dump_dados_clinicos.sql`. O banco da agenda recebe o esquema da outra API. Com o `credenciais.ini` já apontando para o banco, o mesmo resultado da fila clínica sai com:

```text
./venv/bin/python main.py fila
```

O `credenciais.ini` fica na pasta da API e não entra no Git. As seções usadas são `ids`, `oracle`, `postgresql`, `gmail` e `portal`. O modelo vazio está em `credenciais.exemplo.ini`. Na VM, o `instalar.sh` preenche a seção `postgresql` com o PostgreSQL local e mantém as outras seções.

O relatório de extração, gravação e teste único sai pelo Gmail. Os destinatários ficam na primeira coluna de `email_destinatario.xlsx`, com o cabeçalho `E-mail`. Essa planilha também fica fora do Git. Sem endereço nessa coluna, a execução termina e o e-mail não sai.

Antes de agendar, rode um atendimento com a sessão [01-teste-unico.md](01-teste-unico.md).
