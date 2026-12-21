# Instalação no Ubuntu

As duas APIs sobem juntas. O script da raiz instala Python, PostgreSQL, Google Chrome e o ambiente de cada uma. Ele cria os bancos se ainda não existirem, aplica as tabelas e preenche só a seção `postgresql` do `credenciais.ini`.

Os bancos ficam separados:

- `dados_clinicos_tasy_ids` para `GA-API-EnviaDadosClinicosTasyIDS`
- `policlinica_tasy_ids` para `GA-API-ExtraiDadosPacienteIDS`

O script não apaga banco, não extrai o dia e não grava consulta no IDS.

## Na máquina de desenvolvimento

O Git da pasta raiz deixa de fora `credenciais.ini`, `email_destinatario.xlsx`, `venv` e `Logs`. Copie esses arquivos para a VM por fora do clone.

## Na VM

Entre com o usuário `polipb`, pela área de trabalho ou pelo SSH, e clone nesta conta:

```bash
sudo apt-get update
sudo apt-get install -y git
git clone <endereco-do-repositorio>
cd <pasta-clonada>
sudo bash instalar.sh
```

Se o `credenciais.ini` ainda não estiver na VM, o script cria os dois a partir do exemplo e deixa `ids`, `oracle` e `gmail` vazios. Se o arquivo já estiver lá, essas seções permanecem e a seção `postgresql` passa a usar o usuário local `tasyxids`.

A senha desse usuário fica gravada no `credenciais.ini`. O script não mostra a senha na tela.

## O que conferir depois

Preencha `ids`, `oracle` e `gmail` nos dois `credenciais.ini`. O Oracle do Tasy é o da rede do hospital. Os e-mails do relatório entram na coluna `E-mail` de `email_destinatario.xlsx`.

Na pasta da API clínica:

```bash
cd GA-API-EnviaDadosClinicosTasyIDS
./venv/bin/python main.py status
```

`status` e `fila` não abrem o Chrome e não leem o Tasy. O cadastro dos médicos continua em [04-medicos.md](04-medicos.md). O portal e o ciclo estão em [09-portal-e-ciclo.md](09-portal-e-ciclo.md). O primeiro atendimento de verdade continua em [01-teste-unico.md](01-teste-unico.md).

Depois de atualizar o código, rode de novo `sudo bash instalar.sh` para instalar o Flask no ambiente da API clínica. Preencha a seção `portal` do `credenciais.ini`.

O Chrome usa a tela da sessão gráfica. Abra o terminal dentro da área de trabalho remota para o teste do paciente. Pelo SSH a instalação termina, e o Chrome não tem tela para abrir.
