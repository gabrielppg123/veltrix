from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)


def test_consultar_plataforma():
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert resposta.json()["nome"] == "Veltrix"


def test_consultar_saude():
    resposta = cliente.get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "UP"}


def test_documentacao_openapi():
    resposta = cliente.get("/openapi.json")
    assert resposta.status_code == 200
    assert resposta.json()["info"]["title"] == "Veltrix"
