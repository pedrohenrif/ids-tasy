import calendar
import re
from datetime import date, timedelta

_DATA = re.compile(r"(\d{2})[/-](\d{2})[/-](\d{4})")
_ANOS = re.compile(r"(\d+)\s*(?:anos|ano|a(?![a-zà-ú]))", re.IGNORECASE)
_MESES = re.compile(r"(\d+)\s*(?:meses|mês|mes|m(?![a-zà-ú]))", re.IGNORECASE)
_DIAS = re.compile(r"(\d+)\s*(?:dias|dia|d(?![a-zà-ú]))", re.IGNORECASE)
_SO_NUMERO = re.compile(r"^\d{1,3}$")


def data_nascimento_por_idade(texto_idade, data_referencia):
    """Converte a idade exibida no grid em data de nascimento.

    A referência é a data do atendimento. Se a célula já for uma data,
    ela é usada. Anos, meses e dias são subtraídos da referência.
    """
    texto = " ".join((texto_idade or "").split())
    if not texto:
        return None

    data_pronta = _DATA.search(texto)
    if data_pronta:
        dia, mes, ano = (int(parte) for parte in data_pronta.groups())
        return date(ano, mes, dia)

    anos = _ANOS.search(texto)
    meses = _MESES.search(texto)
    dias = _DIAS.search(texto)
    if anos or meses or dias or _SO_NUMERO.match(texto):
        return _subtrair_idade(
            data_referencia,
            int(anos.group(1)) if anos else (int(texto) if _SO_NUMERO.match(texto) else 0),
            int(meses.group(1)) if meses else 0,
            int(dias.group(1)) if dias else 0,
        )
    return None


def formatar_data(valor):
    if valor is None:
        return ""
    return valor.strftime("%d-%m-%Y")


def _subtrair_idade(referencia, anos, meses, dias):
    ano = referencia.year - anos
    mes = referencia.month - meses
    while mes <= 0:
        mes += 12
        ano -= 1
    dia = min(referencia.day, calendar.monthrange(ano, mes)[1])
    return date(ano, mes, dia) - timedelta(days=dias)
