import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from app import VERSION
from gerar_pacote import FILES, gerar


class DistribuicaoTest(unittest.TestCase):
    def test_reproducible_archive_and_extracted_cli(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            a, b = root / "a.zip", root / "b.zip"
            gerar(a)
            gerar(b)
            self.assertEqual(hashlib.sha256(a.read_bytes()).hexdigest(),
                             hashlib.sha256(b.read_bytes()).hexdigest())
            with self.assertRaises(FileExistsError):
                gerar(a)
            with ZipFile(a) as z:
                self.assertIsNone(z.testzip())
                prefix = f"transito-horarios-rn-{VERSION}/"
                self.assertEqual(set(z.namelist()), {prefix + name for name in FILES})
                z.extractall(root)
            app = root / prefix / "app.py"
            fixture = root / prefix / "exemplo.json"
            before = fixture.read_bytes()
            cmd = [sys.executable, str(app)]
            result = subprocess.check_output(cmd + [str(fixture), "--sem-links"], cwd=root)
            self.assertEqual(json.loads(result)["melhor_faixa"], "09:00")
            data = subprocess.check_output(cmd + ["-", "--sem-links", "--csv-detalhado",
                                                  "--entre", "07:00", "09:00"], input=before, cwd=root)
            rows = list(csv.DictReader(io.StringIO(data.decode()), delimiter=";"))
            self.assertEqual([row["hora"] for row in rows], ["09:00", "07:00"])
            self.assertEqual(fixture.read_bytes(), before)
            self.assertEqual(subprocess.check_output(cmd + ["--version"], cwd=root).decode().strip(), VERSION)


if __name__ == "__main__":
    unittest.main()
