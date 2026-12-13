import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
DADOS = {"faixas": [
    {"hora": "00:30", "tempos": [15, 17]},
    {"hora": "12:00", "tempos": [1, 2]},
    {"hora": "23:00", "tempos": [8]},
    {"hora": "23:30", "tempos": [30, 32]},
]}


def cli(*args, dados=DADOS):
    return subprocess.run(
        [sys.executable, str(APP), "-", "--sem-links", *args],
        input=json.dumps(dados), capture_output=True, encoding="utf-8", timeout=10,
    )


class IntervaloCliTest(unittest.TestCase):
    def test_janela_inclusiva_atravessa_meia_noite_e_filtra_recomendacao(self):
        out = cli("--entre", "23:00", "00:30", "--minimo-observacoes", "2")
        self.assertEqual(out.returncode, 0, out.stderr)
        result = json.loads(out.stdout)
        self.assertEqual([f["hora"] for f in result["faixas"]], ["23:00", "00:30", "23:30"])
        self.assertEqual(result["melhor_faixa"], "00:30")
        self.assertNotIn("google_maps", result)

    def test_dia_normal_limites_iguais_e_janela_vazia(self):
        out = cli("--entre", "12:00", "23:00")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual([x["hora"] for x in json.loads(out.stdout)["faixas"]], ["12:00", "23:00"])
        out = cli("--entre", "00:30", "00:30")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(len(json.loads(out.stdout)["faixas"]), 1)
        out = cli("--entre", "01:00", "02:00")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), {"faixas": [], "melhor_faixa": None})
        out = cli("--entre", "01:00", "02:00", "--csv-detalhado")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.splitlines(), cli("--csv-detalhado").stdout.splitlines()[:1])

    def test_recusa_limite_invalido_e_valida_faixas_fora_do_intervalo(self):
        out = cli("--entre", "24:00", "01:00")
        self.assertEqual(out.returncode, 2)
        self.assertIn("HH:MM", out.stderr)
        self.assertFalse(out.stdout)
        dados = {"faixas": DADOS["faixas"] + [{"hora": "11:00", "tempos": []}]}
        out = cli("--entre", "23:00", "00:30", dados=dados)
        self.assertEqual(out.returncode, 2)
        self.assertIn("ao menos uma observação", out.stderr)
        self.assertFalse(out.stdout)
