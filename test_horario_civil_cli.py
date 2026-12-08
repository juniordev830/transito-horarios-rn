"""Verificações locais com faixas inventadas e sem endereços."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


class HorarioCivilCliTest(unittest.TestCase):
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
