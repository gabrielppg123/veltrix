from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import persistencia, processamentos
from app.main import app


@pytest.fixture
def cliente(tmp_path, monkeypatch):
    motor = create_engine('sqlite:///' + str(tmp_path / 'dashboard.sqlite3'))
    persistencia.metadados.create_all(motor)
    monkeypatch.setattr(persistencia, 'motor', lambda: motor)
    with TestClient(app) as cliente:
        yield cliente
    motor.dispose()


def test_dashboard_vazio(cliente):
    resposta = cliente.get('/dashboard')
    assert resposta.status_code == 200
    assert 'Nenhum processamento encontrado' in resposta.text
    assert 'Inteligência de recebíveis' in resposta.text


def test_dashboard_registro_e_filtro(cliente):
    a = processamentos.criar(processamentos.Solicitacao(valores=[1005, 2000]), fonte='credora')
    b = processamentos.criar(processamentos.Solicitacao(valores=[100]), fonte='manual')
    processamentos.executar(a, 1)
    resposta = cliente.get('/dashboard?fonte=credora')
    assert resposta.status_code == 200
    assert 'R$ 30,05' in resposta.text
    assert a in resposta.text and b not in resposta.text
    assert b in cliente.get('/dashboard?fonte=manual').text


def test_dashboard_indisponivel(monkeypatch):
    monkeypatch.setattr(persistencia, 'motor', Mock(side_effect=RuntimeError('senha secreta')))
    resposta = TestClient(app).get('/dashboard')
    assert resposta.status_code == 503
    assert 'Banco de dados indisponível' in resposta.text
    assert 'senha secreta' not in resposta.text


def test_arquivos_estaticos_e_contrato(cliente):
    assert cliente.get('/static/dashboard.css').status_code == 200
    assert cliente.get('/static/dashboard.js').status_code == 200
    assert cliente.get('/').json()['versao'] == '0.4.0'
    assert '/dashboard' not in cliente.get('/openapi.json').json()['paths']
