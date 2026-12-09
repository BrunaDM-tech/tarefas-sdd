"""O servidor cumpre o contrato versionado em openapi.json?

O Schemathesis lê o contrato e gera muitas requisições (válidas e inválidas) para cada
operação. Cada resposta é conferida contra o contrato: sem erro 500, código de status
documentado, corpo e Content-Type conforme o schema.
"""

from pathlib import Path

import schemathesis

from tarefas_sdd.app import criar_app

CONTRATO = Path(__file__).resolve().parents[2] / "openapi.json"

schema = schemathesis.openapi.from_path(CONTRATO)


@schema.parametrize()
def test_servidor_cumpre_o_contrato(case):
    # Um app novo (repositório vazio) por caso, como nos outros testes.
    case.call_and_validate(app=criar_app())
