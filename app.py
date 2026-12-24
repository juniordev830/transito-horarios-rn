'Compare faixas horárias com base nos tempos que você observou no mesmo trajeto.'


from math import isfinite


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    normalized = value.strip()
    try:
        normalized.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("Texto contém caractere Unicode incompleto.") from None
    if len(normalized) > 300 or any(ord(char) < 32 or ord(char) == 127 for char in normalized):
        raise ValueError("Texto deve ter até 300 caracteres, sem controles.")
    return normalized


def numero(value, minimo=0):
    try:
        valido = type(value) in (int, float) and isfinite(value) and value >= minimo
    except OverflowError:
        valido = False
    if not valido:
        raise ValueError(f"Use um número finito a partir de {minimo}.")
    return value


from collections.abc import Mapping, Set
from urllib.parse import urlencode


MODOS = {"carro": "driving", "a-pe": "walking", "bicicleta": "bicycling", "onibus": "transit"}


def _url(acao, parametros):
    url = "https://www.google.com/maps/" + acao + "?" + urlencode({"api": 1, **parametros})
    if len(url) > 2048:
        raise ValueError("O endereço gerado ultrapassa o limite do Google Maps.")
    return url


def rota(origem, destino, modo="carro", paradas=(), evitar_pedagios=False):
    if isinstance(paradas, (str, bytes, Mapping, Set)) or paradas is None:
        raise ValueError("As paradas devem ser uma sequência de endereços.")
    try:
        from itertools import islice
        pontos = [texto(parada) for parada in islice(paradas, 4)]
    except TypeError as exc:
        raise ValueError("As paradas devem ser uma sequência de endereços.") from exc
    if len(pontos) > 3 or any("|" in parada for parada in pontos):
        raise ValueError("Use até 3 paradas por link e evite o caractere |.")
    if not isinstance(modo, str) or modo not in MODOS:
        raise ValueError("Modo desconhecido. Use carro, a-pe, bicicleta ou onibus.")
    if type(evitar_pedagios) is not bool:
        raise ValueError("evitar_pedagios deve ser booleano.")
    params = {"origin": texto(origem), "destination": texto(destino), "travelmode": MODOS[modo]}
    if pontos:
        params["waypoints"] = "|".join(pontos)
    if evitar_pedagios:
        params["avoid"] = "tolls"
    return _url("dir/", params)


from datetime import time
import re


_HORARIO = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")


def _mediana(tempos):
    ordenados = sorted(tempos)
    meio = len(ordenados) // 2
    superior = ordenados[meio]
    if len(ordenados) % 2:
        return superior
    inferior = ordenados[meio - 1]
    return inferior + (superior - inferior) / 2


def _dentro_do_intervalo(hora, inicio, fim):
    if inicio <= fim:
        return inicio <= hora <= fim
    return hora >= inicio or hora <= fim


def run(data, *, minimo_observacoes=1, incluir_links=True, incluir_diagnostico=False,
        entre=None, ate_mediana=None):
    if type(minimo_observacoes) is not int or minimo_observacoes < 1:
        raise ValueError("O mínimo de observações deve ser um inteiro positivo.")
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    if not isinstance(data.get("faixas"), list) or len(data["faixas"]) > 1440:
        raise ValueError("Informe até 1440 faixas horárias em uma lista.")
    if entre is not None and (
        not isinstance(entre, (tuple, list)) or len(entre) != 2
        or any(not isinstance(limite, str) or not _HORARIO.fullmatch(limite) for limite in entre)
    ):
        raise ValueError("Use os dois limites de --entre no formato HH:MM.")
    if ate_mediana is not None:
        try:
            numero(ate_mediana, 0.01)
        except ValueError as exc:
            raise ValueError("--ate-mediana: use um número finito a partir de 0.01 minuto.") from exc
    faixas = []
    horarios = {}
    diagnostico = data.get("diagnostico", False)
    if type(diagnostico) is not bool:
        raise ValueError("diagnostico deve ser booleano.")
    diagnostico = diagnostico or incluir_diagnostico
    for posicao, item in enumerate(data["faixas"], start=1):
        if (not isinstance(item, dict) or not isinstance(item.get("tempos"), list)
                or len(item["tempos"]) > 1000):
            raise ValueError("Cada faixa deve ter uma lista de até 1000 tempos observados.")
        hora_bruta = item.get("hora")
        hora_texto = hora_bruta.strip() if isinstance(hora_bruta, str) else ""
        if not _HORARIO.fullmatch(hora_texto):
            raise ValueError(f"Faixa {posicao}: use horas e minutos locais no formato HH:MM.")
        hora = time.fromisoformat(hora_texto)
        if hora_texto in horarios:
            raise ValueError(
                f"Faixa {posicao}: faixa horária duplicada (primeira ocorrência na faixa {horarios[hora_texto]})."
            )
        horarios[hora_texto] = posicao
        tempos = [numero(x, 0.01) for x in item["tempos"]]
        if not tempos:
            raise ValueError("Informe ao menos uma observação de tempo por faixa.")
        faixas.append({"hora": hora.isoformat(timespec="minutes"),
                       "mediana_minutos": _mediana(tempos), "observacoes": len(tempos)})
        if diagnostico:
            faixas[-1].update(minimo_minutos=min(tempos), maximo_minutos=max(tempos),
                              amplitude_minutos=max(tempos) - min(tempos),
                              amostra_suficiente=len(tempos) >= minimo_observacoes)
    if not faixas:
        raise ValueError("Informe ao menos uma faixa horária.")
    if entre is not None:
        faixas = [f for f in faixas if _dentro_do_intervalo(f["hora"], *entre)]
    if ate_mediana is not None:
        faixas = [f for f in faixas if f["mediana_minutos"] <= ate_mediana]
    faixas.sort(key=lambda item: (item["mediana_minutos"], -item["observacoes"], item["hora"]))
    melhor = next((faixa["hora"] for faixa in faixas
                   if faixa["observacoes"] >= minimo_observacoes), None)
    resultado = {"faixas": faixas, "melhor_faixa": melhor}
    if incluir_links:
        ausentes = [campo for campo in ("origem", "destino") if campo not in data]
        if ausentes:
            campos = " e ".join(ausentes)
            raise ValueError(
                f"Informe {campos} para gerar o link ou use --sem-links para só comparar horários."
            )
        resultado["google_maps"] = rota(data["origem"], data["destino"])
    return resultado


import argparse
from contextlib import contextmanager, nullcontext
import os
import stat
import sys
from relatorio_csv import escrever_csv
import json

MAX_JSON_BYTES = 1_000_000
VERSION = "1.0.0"


class ParserPrivado(argparse.ArgumentParser):
    def error(self, message):
        # argparse normalmente inclui os valores inválidos no diagnóstico.
        # Um valor pode ser um endereço colado por engano.
        self.print_usage(sys.stderr)
        self.exit(2, "Argumentos inválidos. Consulte --help.\n")


@contextmanager
def abrir_arquivo_regular(caminho):
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    fd = os.open(caminho, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("Informe um arquivo JSON regular ou use - para entrada padrão.")
        with os.fdopen(fd, "rb", closefd=False) as arquivo:
            yield arquivo
    finally:
        os.close(fd)


def objeto_sem_campos_repetidos(pares):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            raise ValueError("Campo JSON repetido.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


def main():
    parser = ParserPrivado(description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    parser.add_argument("--minimo-observacoes", type=int, default=1, metavar="N",
                        help="Recomendar somente faixas com pelo menos N viagens observadas")
    parser.add_argument("--entre", nargs=2, metavar=("INÍCIO", "FIM"),
                        help="Selecionar horários locais no intervalo inclusivo HH:MM HH:MM")
    parser.add_argument("--ate-mediana", type=float, metavar="MINUTOS",
                        help="Mostrar somente faixas com mediana até o tempo indicado")
    formato = parser.add_mutually_exclusive_group()
    formato.add_argument("--csv", action="store_true", help="Exportar medianas e contagens em CSV")
    formato.add_argument("--csv-detalhado", action="store_true",
                         help="Exportar também mínimo, máximo, amplitude e suficiência da amostra")
    parser.add_argument("--sem-links", action="store_true", help="Comparar horários sem exigir endereços ou gerar um link")
    parser.add_argument("--ordem-horario", action="store_true", help="Exibir faixas em ordem civil HH:MM; não muda a recomendação")
    args = parser.parse_args()

    try:
        entrada = nullcontext(sys.stdin.buffer) if args.entrada == "-" else abrir_arquivo_regular(args.entrada)
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw,
            object_pairs_hook=objeto_sem_campos_repetidos,
            parse_constant=rejeitar_constante_json,
        )
        result = run(data, minimo_observacoes=args.minimo_observacoes,
                     incluir_links=not args.sem_links, incluir_diagnostico=args.csv_detalhado,
                     entre=args.entre, ate_mediana=args.ate_mediana)
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except OSError:
        parser.exit(2, "Erro nos dados ou na execução: não foi possível ler o arquivo.\n")
    except UnicodeError:
        parser.exit(2, "Codificação inválida: use JSON em UTF-8, UTF-16 ou UTF-32.\n")
    except (KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    if args.ordem_horario:
        result["faixas"].sort(key=lambda faixa: faixa["hora"])
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv or args.csv_detalhado:
        escrever_csv(result, sys.stdout, detalhado=args.csv_detalhado)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
