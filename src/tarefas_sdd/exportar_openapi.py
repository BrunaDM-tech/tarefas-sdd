"""Grava o contrato OpenAPI da API em openapi.json (lido pelo Spectral).

Uso: uv run python -m tarefas_sdd.exportar_openapi
"""

import json
from pathlib import Path

from tarefas_sdd.app import criar_app

DESTINO = Path("openapi.json")


def gerar_texto() -> str:
    return json.dumps(criar_app().openapi(), ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    DESTINO.write_text(gerar_texto(), encoding="utf-8", newline="\n")
    print(f"Contrato gravado em {DESTINO.resolve()}")


if __name__ == "__main__":
    main()
