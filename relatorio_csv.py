import csv


def celula(valor):
    """Mantém texto com aparência de fórmula como texto em planilhas."""
    if isinstance(valor, str) and valor.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + valor
    return valor


COLUNAS = ("hora", "mediana_minutos", "observacoes")
DETALHES = ("minimo_minutos", "maximo_minutos", "amplitude_minutos", "amostra_suficiente")


def linhas(relatorio, *, detalhado=False):
    for item in relatorio["faixas"]:
        base = tuple(item[chave] for chave in COLUNAS)
        if detalhado:
            yield (*base, *(item[chave] for chave in DETALHES[:-1]),
                   "sim" if item["amostra_suficiente"] else "não")
        else:
            yield base


def escrever_csv(relatorio, destino, *, detalhado=False):
    escritor = csv.writer(destino, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\n")
    escritor.writerow((*COLUNAS, *DETALHES) if detalhado else COLUNAS)
    for linha in linhas(relatorio, detalhado=detalhado):
        escritor.writerow([celula(valor) for valor in linha])
