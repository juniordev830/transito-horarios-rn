"""Verificações locais com faixas inventadas e sem endereços."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class HorarioCivilCliTest(unittest.TestCase):
    def test_chronological_output_does_not_change_best_time(self):
        script = Path(__file__).with_name("app.py")
        data = {"faixas": [{"hora": "23:00", "tempos": [10, 12]},
                           {"hora": "00:30", "tempos": [20, 21]},
                           {"hora": "07:00", "tempos": [30, 32]}]}
        raw = json.dumps(data).encode()
        command = [sys.executable, str(script), "-", "--sem-links", "--entre", "23:00", "00:30"]
        result = json.loads(subprocess.check_output([*command, "--ordem-horario"], input=raw))
        self.assertEqual(result["melhor_faixa"], "23:00")
        self.assertEqual([r["hora"] for r in result["faixas"]], ["00:30", "23:00"])
        output = subprocess.check_output([*command, "--ordem-horario", "--csv-detalhado"], input=raw).decode()
        self.assertTrue(output.splitlines()[1].startswith('"00:30";'))
        self.assertTrue(output.splitlines()[2].startswith('"23:00";'))
        self.assertEqual(json.loads(subprocess.check_output(command, input=raw))["melhor_faixa"], "23:00")

    def test_localiza_faixa_e_recupera_json_e_csv(self):
        script = Path(__file__).with_name("app.py")
        with TemporaryDirectory() as directory:
            path = Path(directory) / "faixas-ficticias.json"
            first = {"hora": "07:30", "tempos": [20, 30]}
            second = {"hora": "08:30", "tempos": [10, 20]}
            for item, message in [
                ({"tempos": [10, 20]}, r"Faixa 2: .*HH:MM"),
                ({"hora": "marcador-ficticio-invalido", "tempos": [10]}, r"Faixa 2: .*HH:MM"),
                ({"hora": "07:30", "tempos": [10]}, r"Faixa 2: .*duplicada.*faixa 1"),
            ]:
                with self.subTest(message=message):
                    raw = json.dumps({"faixas": [first, item]}).encode()
                    path.write_bytes(raw)
                    for source, stdin, flags in [(str(path), None, []),
                                                   ("-", raw, ["--csv-detalhado"])]:
                        check = subprocess.run(
                            [sys.executable, str(script), source, "--sem-links", *flags],
                            input=stdin, capture_output=True, timeout=10,
                        )
                        self.assertEqual(check.returncode, 2, check.stderr)
                        self.assertEqual(check.stdout, b"")
                        diagnostic = check.stderr.decode()
                        self.assertRegex(diagnostic, message)
                        self.assertNotRegex(diagnostic, "marcador-ficticio|Traceback")
                    self.assertEqual(path.read_bytes(), raw)

            corrected = json.dumps({"faixas": [first, second]}).encode()
            path.write_bytes(corrected)
            command = [sys.executable, str(script)]
            report = subprocess.check_output([*command, str(path), "--sem-links"], timeout=10)
            self.assertEqual(json.loads(report), {
                "melhor_faixa": "08:30",
                "faixas": [
                    {"hora": "08:30", "mediana_minutos": 15, "observacoes": 2},
                    {"hora": "07:30", "mediana_minutos": 25, "observacoes": 2},
                ],
            })
            csv = subprocess.check_output(
                [*command, "-", "--sem-links", "--csv"], input=corrected, timeout=10,
            ).decode()
            self.assertEqual(csv.splitlines()[1:], ['"08:30";"15.0";"2"', '"07:30";"25.0";"2"'])
            self.assertEqual(path.read_bytes(), corrected)

    def test_chronological_order_combines_filters_with_private_addresses_without_disclosure(self):
        script = Path(__file__).with_name("app.py")
        data = {"origem": "ORIGEM_FICTICIA", "destino": "DESTINO_FICTICIO",
                "faixas": [{"hora": "00:15", "tempos": [9]},
                           {"hora": "22:30", "tempos": [12, 14, 16]},
                           {"hora": "23:45", "tempos": [10, 11, 12]},
                           {"hora": "00:45", "tempos": [25, 27, 29]},
                           {"hora": "08:00", "tempos": [1, 2, 3]}]}
        with TemporaryDirectory() as directory:
            path = Path(directory) / "observacoes.json"
            raw = json.dumps(data).encode()
            path.write_bytes(raw)
            command = [sys.executable, str(script), str(path), "--sem-links",
                       "--entre", "22:00", "01:00", "--ate-mediana", "15",
                       "--minimo-observacoes", "3", "--ordem-horario"]
            report = subprocess.check_output(command, timeout=10)
            result = json.loads(report)
            self.assertEqual(result["melhor_faixa"], "23:45")
            self.assertEqual([f["hora"] for f in result["faixas"]], ["00:15", "22:30", "23:45"])
            self.assertNotIn("google_maps", result)
            csv = subprocess.check_output([*command, "--csv-detalhado"], timeout=10)
            self.assertNotIn(b"ORIGEM_FICTICIA", report + csv)
            self.assertNotIn(b"DESTINO_FICTICIO", report + csv)
            self.assertEqual(path.read_bytes(), raw)
