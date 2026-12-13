import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")
DATA = {"faixas": [
    {"hora": "07:00", "tempos": [9]},
    {"hora": "08:00", "tempos": [8, 12]},
    {"hora": "09:00", "tempos": [10, 20]},
    {"hora": "22:00", "tempos": [8, 10]},
]}


def execute(*args, data=DATA):
    return subprocess.run(
        [sys.executable, str(APP), "-", "--sem-links", *args],
        input=json.dumps(data), capture_output=True, encoding="utf-8",
    )


class TetoMedianaTest(unittest.TestCase):
    def test_inclusive_decimal_goal_combines_with_window_and_sample(self):
        r = execute("--ate-mediana", "10.0", "--entre", "07:00", "10:00",
                    "--minimo-observacoes", "2")
        self.assertEqual(r.returncode, 0, r.stderr)
        result = json.loads(r.stdout)
        self.assertEqual([x["hora"] for x in result["faixas"]], ["07:00", "08:00"])
        self.assertEqual(result["melhor_faixa"], "08:00")

    def test_no_fit_keeps_csv_header_and_json_schema(self):
        json_result = execute("--ate-mediana", "8.5")
        csv_result = execute("--ate-mediana", "8.5", "--csv")
        self.assertEqual(json_result.returncode, 0, json_result.stderr)
        self.assertEqual(json.loads(json_result.stdout), {"faixas": [], "melhor_faixa": None})
        self.assertEqual(csv_result.returncode, 0, csv_result.stderr)
        self.assertEqual(len(csv_result.stdout.splitlines()), 1)
        self.assertIn("mediana_minutos", csv_result.stdout)

    def test_invalid_goal_and_excluded_data_are_rejected(self):
        for value in ("0", "inf", "NaN", "1e999", "zero"):
            with self.subTest(value=value):
                r = execute("--ate-mediana", value)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(r.stdout, "")
                self.assertIn("--ate-mediana", r.stderr)
        r = execute("--ate-mediana", "10", "--entre", "07:00", "08:00",
                    data={"faixas": [*DATA["faixas"], {"hora": "20:00", "tempos": [False]}]})
        self.assertEqual(r.returncode, 2)
        self.assertIn("finito", r.stderr)
