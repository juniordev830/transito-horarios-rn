"""Build a deterministic, source-only, MIT-licensed release ZIP."""
import argparse
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo

from app import VERSION

ROOT = Path(__file__).resolve().parent
FILES = (
    ".github/workflows/tests.yml", ".github/workflows/security.yml",
    "LICENSE", "README.md", "app.py", "relatorio_csv.py", "exemplo.json",
    "docs/ENGENHARIA_REVERSA.md", "docs/PRIVACIDADE_LOCALIZACAO.md",
    "docs/diagnostico-horario-civil.md", "docs/DISTRIBUICAO.md",
    "gerar_pacote.py", "benchmark.py",
    "test_app.py", "test_horario_civil_cli.py", "test_intervalo_cli.py",
    "test_minimo_observacoes.py", "test_nova_funcao.py", "test_regressoes.py",
    "test_route_input_hardening.py", "test_route_text_bounds.py",
    "test_saida_csv.py", "test_stdin.py", "test_teto_mediana.py",
    "test_waypoints_safety.py", "test_privacidade_cli.py", "test_pacote.py",
)


def gerar(destino):
    # Read only enumerated project sources, never private exports or config.
    dados = []
    for caminho in sorted(FILES):
        fonte = ROOT / caminho
        if not fonte.is_file() or fonte.resolve() != fonte:
            raise ValueError("Fonte do pacote ausente ou não regular.")
        dados.append((caminho, fonte.read_bytes()))
    # Exclusive creation to avoid replacing earlier releases or source data.
    with Path(destino).open("xb") as arquivo:
        with ZipFile(arquivo, "w", compression=ZIP_STORED) as pacote:
            for caminho, conteudo in dados:
                info = ZipInfo(f"transito-horarios-rn-{VERSION}/{caminho}", (1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                pacote.writestr(info, conteudo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saida", type=Path, help="Novo arquivo ZIP")
    args = parser.parse_args()
    try:
        gerar(args.saida)
    except FileExistsError:
        parser.exit(2, "O ZIP de destino já existe. Escolha outro nome.\n")
    except (OSError, ValueError):
        parser.exit(2, "Não foi possível criar o pacote. Confira as fontes e o destino.\n")
