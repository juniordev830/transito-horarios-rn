"""The piped CLI should match its existing file-based entry point."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class StdinInputTest(unittest.TestCase):
    def test_piped_example_matches_file(self):
        example = Path(__file__).with_name("exemplo.json")
        command = [sys.executable, str(example.with_name("app.py"))]
        flags = [[], ['--csv']]
        for arguments in flags:
            with self.subTest(arguments=arguments):
                direct = subprocess.check_output([*command, str(example), *arguments])
                piped = subprocess.check_output([*command, "-", *arguments], input=example.read_bytes())
                self.assertEqual(piped, direct)

    def test_missing_route_fields_explain_how_to_compare_without_links(self):
        command = [sys.executable, str(Path(__file__).with_name("app.py")), "-"]
        for enderecos, campos_ausentes in (
            ({}, "origem e destino"),
            ({"origem": "Ponto A"}, "destino"),
            ({"destino": "Ponto B"}, "origem"),
        ):
            with self.subTest(campos_ausentes=campos_ausentes):
                payload = json.dumps({
                    **enderecos,
                    "faixas": [{"hora": "08:00", "tempos": [20]}],
                })
                result = subprocess.run(command, input=payload, encoding="utf-8", capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(f"Informe {campos_ausentes} para gerar o link", result.stderr)
                self.assertIn("--sem-links", result.stderr)

                sem_links = subprocess.run(
                    [*command, "--sem-links"], input=payload, encoding="utf-8",
                    capture_output=True, check=True,
                )
                self.assertEqual(json.loads(sem_links.stdout), {
                    "faixas": [{"hora": "08:00", "mediana_minutos": 20, "observacoes": 1}],
                    "melhor_faixa": "08:00",
                })

    def test_piped_json_preserves_existing_validation(self):
        for payload in [b'{"a": 1, "a": 2}', b"[" * 1500 + b"]" * 1500]:
            with self.subTest(length=len(payload)):
                app = Path(__file__).with_name("app.py")
                result = subprocess.run([sys.executable, str(app), "-"], input=payload, capture_output=True)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertNotIn(b"Traceback", result.stderr)

    def test_rejects_oversized_json_from_file_and_stdin(self):
        from tempfile import TemporaryDirectory
        payload = b" " * 1_000_001
        script = Path(__file__).with_name("app.py")
        with TemporaryDirectory() as directory:
            filename = Path(directory) / "large.json"
            filename.write_bytes(payload)
            for arguments, stdin in (([str(filename)], None), (["-"], payload)):
                with self.subTest(arguments=arguments):
                    result = subprocess.run([sys.executable, str(script), *arguments],
                                            input=stdin, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(b"1 MB", result.stderr)
                    self.assertNotIn(b"Traceback", result.stderr)

    def test_private_diagnostics_and_unreadable_path(self):
        from tempfile import TemporaryDirectory
        script = Path(__file__).with_name("app.py")
        with TemporaryDirectory() as directory:
            file = Path(directory) / "FICTITIOUS_PRIVATE_PATH.json"
            payload = b'{"faixas":[{"hora":"09:00","tempos":[20]}],"FICTITIOUS_PRIVATE_KEY":1,"FICTITIOUS_PRIVATE_KEY":2}'
            file.write_bytes(payload)
            for args in ([str(file)], [str(file) + ".missing"]):
                result = subprocess.run([sys.executable, str(script), *args, "--sem-links"],
                                        capture_output=True, timeout=10)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
                self.assertNotIn(b"FICTITIOUS_PRIVATE_", result.stderr)
            self.assertEqual(file.read_bytes(), payload)

    def test_named_pipe_and_directory_are_rejected_without_blocking(self):
        import os
        from tempfile import TemporaryDirectory
        script = Path(__file__).with_name("app.py")
        with TemporaryDirectory() as directory:
            paths = [Path(directory)]
            if hasattr(os, "mkfifo"):
                pipe = Path(directory) / "fixture.fifo"
                os.mkfifo(pipe)
                paths.append(pipe)
            for path in paths:
                with self.subTest(path=path.name):
                    result = subprocess.run([sys.executable, str(script), str(path), "--sem-links"],
                                            capture_output=True, timeout=2)
                    self.assertEqual((result.returncode, result.stdout), (2, b""))
                    self.assertNotIn(str(path).encode(), result.stderr)
