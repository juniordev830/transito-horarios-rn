import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class ExportacaoCliTest(unittest.TestCase):
    def test_exemplo_completo(self):
        comando = [sys.executable, str(ROOT / "app.py"), str(ROOT / "exemplo.json")]
        dados = subprocess.check_output([*comando, '--csv']).decode("utf-8")
        linhas = list(csv.reader(io.StringIO(dados), delimiter=";"))
        self.assertEqual(linhas[0], ['hora', 'mediana_minutos', 'observacoes'])
        self.assertTrue(all(len(linha) == len(linhas[0]) for linha in linhas))
        self.assertIn('09:00', [celula for linha in linhas[1:] for celula in linha])

    def test_csv_detalhado_respeita_amostra_minima_e_nao_altera_csv_simples(self):
        dados = {"faixas": [
            {"hora": "08:00", "tempos": [10, 30, 20]},
            {"hora": "09:00", "tempos": [5]},
        ]}
        comando = [sys.executable, str(ROOT / "app.py"), "-", "--sem-links", "--minimo-observacoes", "2"]
        entrada = json.dumps(dados).encode("utf-8")
        detalhado = subprocess.check_output([*comando, "--csv-detalhado"], input=entrada, timeout=10)
        linhas = list(csv.reader(io.StringIO(detalhado.decode("utf-8")), delimiter=";"))
        self.assertEqual(linhas, [
            ["hora", "mediana_minutos", "observacoes", "minimo_minutos", "maximo_minutos",
             "amplitude_minutos", "amostra_suficiente"],
            ["09:00", "5", "1", "5", "5", "0", "não"],
            ["08:00", "20", "3", "10", "30", "20", "sim"],
        ])
        dados["diagnostico"] = True
        simples = subprocess.check_output(
            [*comando, "--csv"], input=json.dumps(dados).encode("utf-8"), timeout=10,
        )
        linhas_simples = list(csv.reader(io.StringIO(simples.decode("utf-8")), delimiter=";"))
        self.assertEqual(linhas_simples, [linha[:3] for linha in linhas])

    def test_celulas_com_formulas_e_numeros_negativos(self):
        from relatorio_csv import celula

        self.assertEqual(celula(" =A1"), "' =A1")
        self.assertEqual(celula(-2), -2)
        self.assertEqual(celula("João"), "João")
