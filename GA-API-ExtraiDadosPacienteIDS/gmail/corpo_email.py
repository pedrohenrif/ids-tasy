from html import escape

from gmail.lgpd import data_brasil, nome_lgpd

_AZUL = "#0B4F8A"
_AZUL_CLARO = "#E8F1FA"
_FUNDO = "#F4F7FB"
_TEXTO = "#1F2A37"
_BORDA = "#D5E2F0"
_FONTE = "verdana, sans-serif"


class CorpoEmail:
    def construir(self, versao, pacientes, duracao_segundos, falha=None):
        situacao = "Execução interrompida" if falha else "Execução concluída"
        corpo = _abrir("Extração de pacientes do IDS", situacao, duracao_segundos, versao)
        if falha:
            corpo += _aviso(str(falha))
        corpo += _titulo("Resumo da execução")
        corpo += _tabela(
            ("Resultado", "Quantidade"),
            (("Pacientes percorridos", str(len(pacientes))),),
            alinhamentos=("left", "right"),
        )
        corpo += _titulo("Pacientes")
        linhas = [
            (
                nome_lgpd(paciente.get("nm_paciente")),
                data_brasil(paciente.get("dt_nascimento")),
                paciente.get("ds_data") or "",
            )
            for paciente in pacientes
        ] or [("Nenhum paciente percorrido nesta execução.", "", "")]
        corpo += _tabela(("Nome do paciente", "Data de nascimento", "Data Atendimento"), linhas)
        corpo += _fechar()
        return corpo


def _abrir(titulo, situacao, duracao_segundos, versao):
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{_FUNDO}; margin:0; padding:24px 0;">
  <tr><td align="center">
    <table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:640px; background:#ffffff; border:1px solid {_BORDA};">
      <tr>
        <td style="background:{_AZUL}; padding:22px 24px; font-family:{_FONTE};">
          <div style="color:#ffffff; font-size:18px; font-weight:bold;">GHR</div>
          <div style="color:#D6E6F5; font-size:13px; margin-top:4px;">{escape(titulo)}</div>
        </td>
      </tr>
      <tr>
        <td style="padding:20px 24px 8px 24px; font-family:{_FONTE}; color:{_TEXTO}; font-size:14px;">
          <strong>{escape(situacao)}</strong><br>
          Tempo: {duracao_segundos:.2f} segundos
        </td>
      </tr>
      <tr><td style="padding:8px 24px 24px 24px;">
"""


def _fechar():
    return f"""
      </td></tr>
      <tr>
        <td style="background:{_AZUL_CLARO}; padding:12px 24px; font-family:{_FONTE}; color:{_AZUL}; font-size:11px;">
          Relatório automático da API GHR
        </td>
      </tr>
    </table>
  </td></tr>
</table>
"""


def _titulo(texto):
    return (
        f"<p style='font-family:{_FONTE}; font-size:15px; font-weight:bold; "
        f"color:{_AZUL}; margin:18px 0 8px 0;'>{escape(texto)}</p>"
    )


def _aviso(texto):
    return (
        f"<p style='font-family:{_FONTE}; font-size:13px; color:#8A1F11; "
        f"background:#FDECEC; border:1px solid #F3C1C1; padding:10px 12px;'>"
        f"{escape(texto)}</p>"
    )


def _tabela(colunas, linhas, alinhamentos=None):
    alinhamentos = alinhamentos or tuple("left" for _ in colunas)
    html = (
        f"<table role='presentation' width='100%' cellpadding='0' cellspacing='0' "
        f"style='border-collapse:collapse; width:100%; font-family:{_FONTE}; font-size:13px;'>"
    )
    html += "<tr>"
    for indice, coluna in enumerate(colunas):
        html += (
            f"<th align='{alinhamentos[indice]}' style='background:{_AZUL}; color:#ffffff; "
            f"padding:10px 12px; border:1px solid {_AZUL}; font-weight:bold;'>{escape(coluna)}</th>"
        )
    html += "</tr>"
    for indice_linha, linha in enumerate(linhas):
        fundo = "#ffffff" if indice_linha % 2 == 0 else _AZUL_CLARO
        html += "<tr>"
        for indice, valor in enumerate(linha):
            html += (
                f"<td align='{alinhamentos[indice]}' style='background:{fundo}; color:{_TEXTO}; "
                f"padding:10px 12px; border:1px solid {_BORDA};'>{escape(str(valor))}</td>"
            )
        html += "</tr>"
    html += "</table>"
    return html
