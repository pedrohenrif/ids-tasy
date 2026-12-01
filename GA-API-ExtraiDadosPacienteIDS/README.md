# GA-API-ExtraiDadosPacienteIDS

Automação do IDS Saúde da Policlínica Pato Branco. O fluxo faz o login, filtra os atendimentos de 21/09/2026 na unidade 309 e grava cada paciente no banco auxiliar.

A navegação no Tasy fica na API `GA-API-InseriDadosIDSxTasy`. O insert e o update no banco auxiliar, sem Chrome, ficam na API `GA-API-InseriDadosBancoIDSxTasy`.

## Requisitos

- Python **3.10** ou superior
- Google Chrome
- Arquivo `credenciais.ini` na raiz desta API

## Ambiente virtual e dependências

```powershell
py -3.10 -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

### Ativar e executar

```powershell
.\venv\Scripts\Activate.ps1
python main.py
```

Sem ativar o `venv`:

```powershell
.\venv\Scripts\python.exe main.py
```

## Estrutura do projeto

```text
.
├── main.py              # Login, filtro e coleta dos pacientes
├── credenciais.ini      # IDS e PostgreSQL auxiliar
├── requirements.txt
├── README.md
├── Logs/                # Log de cada execução
├── log/                 # Configuração de logging
├── configuracao/        # Leitura do credenciais.ini
├── banco_de_dados/
│   └── postgresql/      # Tabela pacientes_agendamento_consultas
│       └── queries/
└── ids/                 # Automação do IDS Saúde
    ├── idade.py         # Idade do grid para data de nascimento
    └── seletores/
```

## Configuração (`credenciais.ini`)

O arquivo local não entra no Git. As senhas ficam só nele.

```ini
[ids]
url =
usuario =
senha =

[postgresql]
usuario =
senha =
host = localhost
port = 5432
dbname = policlinica_tasy_ids
```

## Fluxo da execução

1. Carrega URL e credenciais do IDS.
2. Abre o Chrome maximizado na URL configurada, em escala de 80%, sem alterar o CSS da página.
3. Preenche usuário (`O53_id-inputEl`).
4. Preenche senha (`O57_id-inputEl`).
5. Clica em Acessar (`O5B_id-btnEl`).
6. Clica em Confirmar acesso (`OE0_id-btnEl`).
7. Clica em Atendimento de Consultas e espera 5 segundos.
8. Limpa a data com Ctrl+A e Delete e grava a data fixa de teste `21/09/2026` (`21092026`). O IDS aplica a máscara.
9. Clica em Carregar e espera 3 segundos.
10. Abre a unidade de saúde e seleciona `309 – INSTITUTO POLICLINICA DE PATO BRANCO – IPPB (HABILITAÇÕES E ACESSO)`.
11. Garante marcados os checkboxes Recepcionados, Agendados, Não atendidos, Atendimento triagem, Encaminhamento triagem e Atendimento consultas. Os que já estiverem marcados permanecem assim.
12. Percorre cada linha visível do grid. Lê nome e idade, calcula a data de nascimento com base em 21/09/2026 e abre a ficha com dois cliques.
13. Na ficha, lê CNS, sexo, telefone, celular, data e hora. Data e hora saem do campo visível da ficha aberta: o IDS conserva o input anterior, vazio, com o mesmo id. Em seguida clica em Cancelar e grava o paciente em `pacientes_agendamento_consultas`. Se o paciente já existir sem data ou hora, a nova leitura preenche esses dois campos.
14. Desce o grid até não haver paciente novo.
15. Encerra o navegador, envia o relatório por e-mail e grava o log em `Logs/`.

O e-mail usa os destinatários de `email_destinatario.xlsx` e o remetente da seção `[gmail]`. O nome sai como primeiro nome e a inicial do último sobrenome. A data de nascimento vai no padrão brasileiro, junto com `ds_data`.

A idade `45a 3m 2d`, `45 anos` ou `45` vira data de nascimento subtraindo esse período de 21/09/2026. Se a célula já vier como data, ela é usada. O texto original da idade fica em `ds_idade`.
