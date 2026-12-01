_PARTICULAS = {"da", "de", "do", "das", "dos", "e"}


def nome_lgpd(nome):
    """Primeiro nome e a primeira letra do último sobrenome."""
    partes = [parte for parte in (nome or "").split() if parte.casefold() not in _PARTICULAS]
    if not partes:
        return ""
    if len(partes) == 1:
        return partes[0]
    return f"{partes[0]} {partes[-1][0].upper()}."


def data_brasil(valor):
    if valor is None or valor == "":
        return ""
    if hasattr(valor, "strftime"):
        return valor.strftime("%d/%m/%Y")
    return str(valor)
