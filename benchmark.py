"""Benchmark local synthetic histories; no maps requests or private input."""
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

from app import MAX_JSON_BYTES

APP = Path(__file__).with_name("app.py")


def medir():
    for faixas, amostras in [(10, 10), (100, 100), (1000, 100), (1440, 100)]:
        payload = json.dumps({
            "faixas": [{"hora": f"{indice // 60:02d}:{indice % 60:02d}",
                        "tempos": [10 + (indice + volta) % 70 for volta in range(amostras)]}
                       for indice in range(faixas)]
        }, separators=(",", ":")).encode()
        assert len(payload) <= MAX_JSON_BYTES
        medidas = []
        for _ in range(5):
            inicio = perf_counter()
            resultado = subprocess.run(
                [sys.executable, str(APP), "-", "--sem-links", "--csv-detalhado"],
                input=payload, capture_output=True, check=True, timeout=20,
            )
            medidas.append((perf_counter() - inicio) * 1000)
            assert len(resultado.stdout.splitlines()) == faixas + 1
        print(f"{faixas} faixas x {amostras} observações; {len(payload)} bytes; mediana {median(medidas):.2f} ms")


if __name__ == "__main__":
    medir()
