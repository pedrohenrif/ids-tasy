#!/bin/bash
# Instala as duas APIs nesta VM Ubuntu: Python, PostgreSQL, Chrome e os ambientes.
# Rode na raiz do repositório, no usuário da VM:
#   sudo bash instalar.sh
# Não apaga banco existente e não grava paciente no IDS.

set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
  exec sudo bash "$0" "$@"
fi

RAIZ="$(cd "$(dirname "$0")" && pwd)"
CLINICO="$RAIZ/GA-API-EnviaDadosClinicosTasyIDS"
AGENDA="$RAIZ/GA-API-ExtraiDadosPacienteIDS"
APP_USER="${SUDO_USER:-}"

if [ -z "$APP_USER" ] || [ "$APP_USER" = "root" ]; then
  APP_USER="$(stat -c '%U' "$RAIZ")"
fi

if [ "$APP_USER" = "root" ]; then
  echo "Execute com o usuário da VM: sudo bash instalar.sh"
  exit 1
fi

if [ ! -d "$CLINICO" ] || [ ! -d "$AGENDA" ]; then
  echo "As duas pastas das APIs precisam estar ao lado deste script."
  exit 1
fi

if ! runuser -u "$APP_USER" -- test -w "$CLINICO" || ! runuser -u "$APP_USER" -- test -w "$AGENDA"; then
  echo "O usuário ${APP_USER} precisa gravar nas pastas das APIs. Clone o repositório com esse usuário e rode o script em seguida."
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

echo "Instalando Python e PostgreSQL..."
apt-get update
apt-get install -y \
  python3 \
  python3-venv \
  python3-pip \
  python3-dev \
  build-essential \
  postgresql \
  postgresql-contrib \
  ca-certificates \
  curl \
  gnupg \
  openssl \
  git

python3 - <<'PY'
import sys
if sys.version_info < (3, 10):
    raise SystemExit(
        "Esta VM tem Python %d.%d. As APIs pedem Python 3.10 ou superior."
        % sys.version_info[:2]
    )
PY

CHROME_OK=1
if ! command -v google-chrome >/dev/null 2>&1 && ! command -v google-chrome-stable >/dev/null 2>&1; then
  if [ "$(dpkg --print-architecture)" != "amd64" ]; then
    echo "O pacote do Google Chrome usado aqui é amd64. Arquitetura desta VM: $(dpkg --print-architecture)."
    CHROME_OK=0
  else
  echo "Instalando Google Chrome..."
  install -d -m 0755 /usr/share/keyrings
  rm -f /usr/share/keyrings/google-chrome.gpg
  curl -fsSL https://dl.google.com/linux/linux_signing_key.pub \
    | gpg --dearmor -o /usr/share/keyrings/google-chrome.gpg
  echo "deb [arch=amd64 signed-by=/usr/share/keyrings/google-chrome.gpg] http://dl.google.com/linux/chrome/deb/ stable main" \
    > /etc/apt/sources.list.d/google-chrome.list
  apt-get update
  if ! apt-get install -y google-chrome-stable; then
    CHROME_OK=0
  fi
  fi
fi

systemctl enable postgresql
systemctl start postgresql

ler_senha() {
  python3 - "$1" <<'PY'
import configparser
import sys

caminho = sys.argv[1]
config = configparser.ConfigParser(interpolation=None)
if not config.read(caminho, encoding="utf-8"):
    raise SystemExit(0)
if config.has_option("postgresql", "senha"):
    valor = config.get("postgresql", "senha").strip()
    if valor:
        sys.stdout.write(valor)
PY
}

senha_conecta() {
  PGPASSWORD="$1" psql -h 127.0.0.1 -U tasyxids -d postgres -tAc "SELECT 1" >/dev/null 2>&1
}

aplicar_sql_role() {
  local sql
  sql="$(mktemp)"
  chmod 600 "$sql"
  ACAO="$1" DESTINO="$sql" SENHA_PG="$SENHA_PG" python3 - <<'PY'
import os

senha = os.environ["SENHA_PG"].replace("'", "''")
if os.environ["ACAO"] == "criar":
    comando = f"CREATE ROLE tasyxids LOGIN PASSWORD '{senha}';\n"
else:
    comando = f"ALTER ROLE tasyxids PASSWORD '{senha}';\n"
with open(os.environ["DESTINO"], "w", encoding="utf-8") as arquivo:
    arquivo.write(comando)
PY
  chown postgres:postgres "$sql"
  runuser -u postgres -- psql -v ON_ERROR_STOP=1 -f "$sql"
  rm -f "$sql"
}

ROLE="$(runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_roles WHERE rolname='tasyxids'" | tr -d '[:space:]')"
SENHA_INI=""
for arquivo in "$CLINICO/credenciais.ini" "$AGENDA/credenciais.ini"; do
  candidata="$(ler_senha "$arquivo" || true)"
  if [ -n "$candidata" ]; then
    SENHA_INI="$candidata"
    break
  fi
done

if [ "$ROLE" != "1" ]; then
  if [ -n "$SENHA_INI" ]; then
    SENHA_PG="$SENHA_INI"
  else
    SENHA_PG="$(openssl rand -hex 24)"
  fi
  aplicar_sql_role criar
  echo "Usuário PostgreSQL tasyxids criado. A senha fica só no credenciais.ini."
else
  if [ -n "$SENHA_INI" ] && senha_conecta "$SENHA_INI"; then
    SENHA_PG="$SENHA_INI"
  else
    SENHA_PG="$(openssl rand -hex 24)"
    aplicar_sql_role alterar
    echo "Senha local do PostgreSQL atualizada e gravada na seção postgresql."
  fi
fi

criar_banco() {
  local nome="$1"
  local existe
  existe="$(runuser -u postgres -- psql -tAc "SELECT 1 FROM pg_database WHERE datname='${nome}'" | tr -d '[:space:]')"
  if [ "$existe" = "1" ]; then
    echo "Banco mantido: ${nome}"
  else
    runuser -u postgres -- psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE ${nome} OWNER tasyxids;"
    echo "Banco criado: ${nome}"
  fi
}

criar_banco dados_clinicos_tasy_ids
criar_banco policlinica_tasy_ids

SENHA_PG="$SENHA_PG" python3 - "$CLINICO" "$AGENDA" <<'PY'
import configparser
import os
import sys

senha = os.environ["SENHA_PG"]
clinico, agenda = sys.argv[1:]
pares = (
    (clinico, "dados_clinicos_tasy_ids"),
    (agenda, "policlinica_tasy_ids"),
)

for pasta, dbname in pares:
    destino = os.path.join(pasta, "credenciais.ini")
    exemplo = os.path.join(pasta, "credenciais.exemplo.ini")
    config = configparser.ConfigParser(interpolation=None)
    if os.path.isfile(destino):
        config.read(destino, encoding="utf-8")
    elif os.path.isfile(exemplo):
        config.read(exemplo, encoding="utf-8")
    if not config.has_section("postgresql"):
        config.add_section("postgresql")
    config.set("postgresql", "usuario", "tasyxids")
    config.set("postgresql", "senha", senha)
    config.set("postgresql", "host", "localhost")
    config.set("postgresql", "port", "5432")
    config.set("postgresql", "dbname", dbname)
    with open(destino, "w", encoding="utf-8") as arquivo:
        config.write(arquivo)
    os.chmod(destino, 0o600)
PY

chown "$APP_USER:$APP_USER" "$CLINICO/credenciais.ini" "$AGENDA/credenciais.ini"

aplicar_esquema() {
  local banco="$1"
  local arquivo="$2"
  PGPASSWORD="$SENHA_PG" psql \
    -h 127.0.0.1 \
    -U tasyxids \
    -d "$banco" \
    -v ON_ERROR_STOP=1 \
    -f "$arquivo"
}

echo "Conferindo as tabelas..."
aplicar_esquema dados_clinicos_tasy_ids "$CLINICO/fila/postgresql/dump_dados_clinicos.sql"
aplicar_esquema policlinica_tasy_ids "$AGENDA/banco_de_dados/postgresql/esquema_pacientes.sql"

preparar_api() {
  local pasta="$1"
  echo "Preparando ambiente Python em ${pasta}..."
  if [ ! -d "$pasta/venv" ]; then
    runuser -u "$APP_USER" -- python3 -m venv "$pasta/venv"
  fi
  runuser -u "$APP_USER" -- "$pasta/venv/bin/pip" install --upgrade pip
  runuser -u "$APP_USER" -- "$pasta/venv/bin/pip" install -r "$pasta/requirements.txt"
  if [ ! -f "$pasta/email_destinatario.xlsx" ]; then
    runuser -u "$APP_USER" -- "$pasta/venv/bin/python" - "$pasta/email_destinatario.xlsx" <<'PY'
import sys
import openpyxl

caminho = sys.argv[1]
planilha = openpyxl.Workbook()
aba = planilha.active
aba.title = "Destinatarios"
aba["A1"] = "E-mail"
planilha.save(caminho)
PY
  fi
  chown "$APP_USER:$APP_USER" "$pasta/email_destinatario.xlsx" 2>/dev/null || true
}

preparar_api "$CLINICO"
preparar_api "$AGENDA"

echo "Conferindo a fila clínica..."
runuser -u "$APP_USER" -- "$CLINICO/venv/bin/python" "$CLINICO/main.py" fila
runuser -u "$APP_USER" -- "$CLINICO/venv/bin/python" "$CLINICO/main.py" status

echo
echo "Instalação concluída."
echo "PostgreSQL local: usuário tasyxids, bancos dados_clinicos_tasy_ids e policlinica_tasy_ids."
echo "A seção postgresql dos dois credenciais.ini aponta para esses bancos."
echo "Preencha nos arquivos as seções ids, oracle e gmail. O Oracle do Tasy é lido da própria VM, com a rede do hospital."
echo "Os destinatários do relatório entram na coluna E-mail de email_destinatario.xlsx."
echo "O Chrome abre na sessão gráfica. Rode o teste de um paciente pelo terminal da área de trabalho, não só pelo SSH."
if [ "$CHROME_OK" != "1" ]; then
  echo "O Google Chrome não instalou. As tabelas e os ambientes Python ficaram prontos; instale o Chrome e rode este script de novo."
  exit 1
fi
