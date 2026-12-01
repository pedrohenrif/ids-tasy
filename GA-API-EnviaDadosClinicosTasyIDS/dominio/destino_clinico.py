import unicodedata


def linhas_de_alta(texto):
    """Linhas de alta com acompanhamento no município ou na regional.

    Essas linhas ficam na anamnese e nas observações do CID.
    Elas não viram encaminhamento nem lista de espera.
    """
    encontradas = []
    for linha in (texto or "").splitlines():
        limpa = " ".join(linha.split()).strip()
        if limpa and _linha_de_alta(limpa):
            encontradas.append(limpa)
    return encontradas


def eh_alta(texto):
    return bool(linhas_de_alta(texto))


def tem_retorno(texto):
    compacto = _sem_acento(texto).upper()
    return "SOLICITO" in compacto or "RETORNO EM" in compacto


def destino_clinico(exames, conduta):
    """Escolhe alta ou encaminhamento a partir do texto já separado."""
    bloco = (exames or "").strip()
    nota = (conduta or "").strip()
    if bloco and tem_retorno(bloco) and not linhas_de_alta(bloco):
        return "encaminhamento"
    if linhas_de_alta(bloco) or linhas_de_alta(nota):
        return "alta"
    return "encaminhamento"


def _linha_de_alta(linha):
    compacto = _sem_acento(linha).upper()
    if "ALTA DO AMBULATORIO" in compacto:
        return True
    return "ACOMPANHAMENTO" in compacto and ("MUNICIP" in compacto or "REGIONAL" in compacto)


def _sem_acento(texto):
    base = unicodedata.normalize("NFD", texto or "")
    return "".join(caractere for caractere in base if unicodedata.category(caractere) != "Mn")
