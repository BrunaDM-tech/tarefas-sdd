"""O arquivo openapi.json versionado precisa ser igual ao contrato que o app gera.

O Spectral (linter de OpenAPI) lê esse arquivo; se ele ficar desatualizado,
o lint estaria verificando um contrato que não é mais o da API.
"""

import json
from pathlib import Path

from tarefas_sdd.app import criar_app

ARQUIVO = Path(__file__).resolve().parents[2] / "openapi.json"
COMO_CORRIGIR = "Rode: uv run python -m tarefas_sdd.exportar_openapi"


def test_openapi_json_existe():
    assert ARQUIVO.is_file(), f"openapi.json não encontrado. {COMO_CORRIGIR}"


def test_openapi_json_igual_ao_gerado_pelo_app():
    salvo = json.loads(ARQUIVO.read_text(encoding="utf-8"))
    assert salvo == criar_app().openapi(), f"openapi.json desatualizado. {COMO_CORRIGIR}"


def test_exportador_gera_o_mesmo_conteudo():
    from tarefas_sdd.exportar_openapi import gerar_texto

    assert json.loads(gerar_texto()) == criar_app().openapi()
