import pytest
from fastapi.testclient import TestClient

from tarefas_sdd.app import criar_app


@pytest.fixture
def cliente() -> TestClient:
    """Um app novo (com repositório vazio) para cada teste."""
    return TestClient(criar_app())
