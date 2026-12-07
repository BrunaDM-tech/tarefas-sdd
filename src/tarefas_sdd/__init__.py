def main() -> None:
    """Sobe a API de Tarefas em http://127.0.0.1:8000."""
    import uvicorn

    uvicorn.run("tarefas_sdd.app:app", host="127.0.0.1", port=8000)
