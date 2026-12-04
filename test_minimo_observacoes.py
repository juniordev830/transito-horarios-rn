import json
from pathlib import Path
import subprocess
import sys
import unittest

from app import run


class HistoricoMinimoTest(unittest.TestCase):
    def setUp(self):
        self.dados = {"origem": "A", "destino": "B", "faixas": [
            {"hora": "06:00", "tempos": [8]},
            {"hora": "07:00", "tempos": [20, 30]},
            {"hora": "08:00", "tempos": [30, 25, 20]},
        ]}

    def test_so_recomenda_horarios_com_historico_suficiente(self):
        original = run(self.dados)
        self.assertEqual(original["melhor_faixa"], "06:00")
        for minimo in (2, 3):
            resultado = run(self.dados, minimo_observacoes=minimo)
            self.assertEqual(resultado["melhor_faixa"], "08:00")
            self.assertEqual(resultado["faixas"], original["faixas"])

    def test_amostra_insuficiente_preserva_observacoes(self):
        resultado = run(self.dados, minimo_observacoes=4)
        self.assertIsNone(resultado["melhor_faixa"])
        self.assertEqual(len(resultado["faixas"]), 3)

    def test_minimo_invalido(self):
        for minimo in (0, -1, True, 1.5):
            with self.subTest(minimo=minimo), self.assertRaises(ValueError):
                run(self.dados, minimo_observacoes=minimo)

    def test_cli(self):
        root = Path(__file__).resolve().parent
        comando = [sys.executable, root / "app.py", root / "exemplo.json", "--minimo-observacoes"]
        resultado = subprocess.run([*comando, "4"], capture_output=True, check=True)
        self.assertIsNone(json.loads(resultado.stdout)["melhor_faixa"])
        invalido = subprocess.run([*comando, "0"], capture_output=True)
        self.assertEqual(invalido.returncode, 2)
        self.assertFalse(invalido.stdout)

    def test_cli_sem_links_compara_horarios_sem_enderecos(self):
        root = Path(__file__).resolve().parent
        dados = {**self.dados, "diagnostico": True}
        del dados["origem"], dados["destino"]
        resultado = subprocess.run(
            [sys.executable, root / "app.py", "-", "--sem-links", "--minimo-observacoes", "2"],
            input=json.dumps(dados), capture_output=True, encoding="utf-8", timeout=5,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        relatorio = json.loads(resultado.stdout)
        self.assertNotIn("google_maps", relatorio)
        self.assertEqual(relatorio["melhor_faixa"], "08:00")
        self.assertEqual([f["amostra_suficiente"] for f in relatorio["faixas"]], [False, True, True])

    def test_cli_sem_links_preserva_csv_sem_enderecos(self):
        root = Path(__file__).resolve().parent
        comando = [sys.executable, root / "app.py", "-", "--csv"]
        detalhado = subprocess.run(
            comando, input=json.dumps(self.dados), capture_output=True, encoding="utf-8", timeout=5, check=True,
        )
        resultado = subprocess.run(
            [*comando, "--sem-links"], input=json.dumps({"faixas": self.dados["faixas"]}),
            capture_output=True, encoding="utf-8", timeout=5,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(resultado.stdout, detalhado.stdout)
