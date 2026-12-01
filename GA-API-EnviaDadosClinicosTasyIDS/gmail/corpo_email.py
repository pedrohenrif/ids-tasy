from html import escape

from gmail.lgpd import data_brasil, nome_lgpd

_AZUL = "#0B4F8A"
_AZUL_CLARO = "#E8F1FA"
_FUNDO = "#F4F7FB"
_TEXTO = "#1F2A37"
_BORDA = "#D5E2F0"
_FONTE = "verdana, sans-serif"

ROTULOS = {
    "inserida": "Incluído na fila",
    "atualizada": "Atualizado na fila",
    "mantida": "Mantido",
    "gravado_ids": "Gravado no IDS",
    "erro": "Erro",
    "extraido": "Permanece na fila",
}


class CorpoEmail:
    def construir(self, versao, etapa, linhas, duracao_segundos, falha=None):
        situacao = "Execução interrompida" if falha else "Execução concluída"
        corpo = _abrir(etapa, situacao, duracao_segundos, versao)
        if falha:
            corpo += _aviso(str(falha))
        corpo += _titulo("Resumo")
        corpo += _tabela(
            ("Resultado", "Quantidade"),
            _resumo(linhas),
            alinhamentos=("left", "right"),
        )
        corpo += _titulo("Por médico")
        corpo += _tabela(
            ("Médico", "Pacientes", "Concluídos", "Erros"),
            _por_medico(linhas),
            alinhamentos=("left", "right", "right", "right"),
        )
        corpo += _titulo("Atendimentos")
        corpo += _tabela(
            ("Médico", "Paciente", "Atendimento", "Data", "Resultado", "Detalhe"),
            _atendimentos(linhas),
        )
        corpo += _fechar()
        return corpo


def _resumo(linhas):
    if not linhas:
        return (("Nenhum atendimento nesta execução.", "0"),)
    contagem = {}
    for linha in linhas:
        contagem[linha.get("resultado") or ""] = contagem.get(linha.get("resultado") or "", 0) + 1
    return tuple(
        (ROTULOS.get(resultado, resultado or "Sem resultado"), str(quantidade))
        for resultado, quantidade in contagem.items()
    )


def _por_medico(linhas):
    grupos = {}
    for linha in linhas:
        medico = linha.get("medico") or "Sem médico"
        grupo = grupos.setdefault(medico, {"total": 0, "concluidos": 0, "erros": 0})
        grupo["total"] += 1
        if linha.get("resultado") == "erro":
            grupo["erros"] += 1
        elif linha.get("resultado") in ("inserida", "atualizada", "gravado_ids"):
            grupo["concluidos"] += 1
    if not grupos:
        return (("Nenhum médico nesta execução.", "", "", ""),)
    return tuple(
        (medico, str(grupo["total"]), str(grupo["concluidos"]), str(grupo["erros"]))
        for medico, grupo in grupos.items()
    )


def _atendimentos(linhas):
    if not linhas:
        return (("Nenhum atendimento processado nesta execução.", "", "", "", "", ""),)
    return tuple(
        (
            linha.get("medico") or "",
            nome_lgpd(linha.get("paciente")),
            linha.get("atendimento") or "",
            data_brasil(linha.get("data")),
            ROTULOS.get(linha.get("resultado"), linha.get("resultado") or ""),
            linha.get("detalhe") or "",
        )
        for linha in linhas
    )


def _abrir(titulo, situacao, duracao_segundos, versao):
    return f"""
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{_FUNDO}; margin:0; padding:24px 0;">
  <tr><td align="center">
    <table role="presentation" width="720" cellpadding="0" cellspacing="0" style="width:720px; background:#ffffff; border:1px solid {_BORDA};">
      <tr>
        <td style="background:{_AZUL}; padding:22px 24px; font-family:{_FONTE};">
          <div style="color:#ffffff; font-size:18px; font-weight:bold;">GHR</div>
          <div style="color:#D6E6F5; font-size:13px; margin-top:4px;">{escape(titulo)}</div>
        </td>
      </tr>
      <tr>
        <td style="padding:20px 24px 8px 24px; font-family:{_FONTE}; color:{_TEXTO}; font-size:14px;">
          <strong>{escape(situacao)}</strong><br>
          Tempo: {duracao_segundos:.2f} segundos<br>
          <span style="color:#5C6B7A; font-size:12px;">{escape(versao)}</span>
        </td>
      </tr>
      <tr><td style="padding:8px 24px 24px 24px;">
"""


def _fechar():
    return f"""
      </td></tr>
      <tr>
        <td style="background:{_AZUL_CLARO}; padding:12px 24px; font-family:{_FONTE}; color:{_AZUL}; font-size:11px;">
          Relatório automático da integração de dados clínicos Tasy para IDS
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
