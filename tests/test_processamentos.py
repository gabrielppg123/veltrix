import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import mensageria, persistencia, processamentos, worker
from app.main import app


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    motor = create_engine('sqlite:///' + str(tmp_path / 'teste.sqlite3'))
    persistencia.metadados.create_all(motor)
    monkeypatch.setattr(persistencia, 'motor', lambda: motor)
    yield
    motor.dispose()


def criar(falhas=0):
    return processamentos.criar(processamentos.Solicitacao(valores=[100, 201], falhas_simuladas=falhas))


def entregar(canal, identificador, tentativa):
    worker.receber(canal, SimpleNamespace(delivery_tag=1), None,
                   json.dumps({'id': identificador, 'tentativa': tentativa}).encode())


def test_consolidacao():
    assert processamentos.consolidar([100, 201]) == {'quantidade': 2, 'total_centavos': 301, 'media_centavos': '150.50'}


def test_api_publica(monkeypatch):
    publicar = Mock()
    monkeypatch.setattr(mensageria, 'publicar', publicar)
    cliente = TestClient(app)
    resposta = cliente.post('/processamentos', json={'valores': [100, 201]})
    assert resposta.status_code == 202
    identificador = resposta.json()['id']
    publicar.assert_called_once_with(identificador)
    assert cliente.get(f'/processamentos/{identificador}').json()['estado'] == 'na_fila'
    assert cliente.post('/processamentos', json={'valores': [-1]}).status_code == 422


def test_api_falha_publicacao(monkeypatch):
    monkeypatch.setattr(mensageria, 'publicar', Mock(side_effect=RuntimeError()))
    cliente = TestClient(app)
    resposta = cliente.post('/processamentos', json={'valores': [100]})
    assert resposta.status_code == 503
    identificador = resposta.json()['detail']['id']
    assert cliente.get(f'/processamentos/{identificador}').json()['estado'] == 'publicacao_incerta'


def test_ack_e_idempotencia():
    identificador = criar()
    canal = Mock()
    entregar(canal, identificador, 1)
    entregar(canal, identificador, 1)
    assert canal.basic_ack.call_count == 2
    dados = processamentos.consultar(identificador)
    assert dados['tentativas'] == 1 and dados['duplicatas'] == 1
    assert dados['resultado']['total_centavos'] == 301


def test_retry_e_recuperacao(monkeypatch):
    enviar = Mock()
    monkeypatch.setattr(mensageria, 'enviar', enviar)
    canal = Mock()
    identificador = criar(1)
    entregar(canal, identificador, 1)
    enviar.assert_called_once_with(canal, identificador, 2, mensageria.ROTA_RETRY)
    assert processamentos.consultar(identificador)['estado'] == 'aguardando_retry'
    entregar(canal, identificador, 2)
    assert processamentos.consultar(identificador)['estado'] == 'concluido'


def test_retry_sem_confirmacao_nao_ack(monkeypatch):
    monkeypatch.setattr(mensageria, 'enviar', Mock(side_effect=RuntimeError()))
    canal = Mock()
    with pytest.raises(RuntimeError):
        entregar(canal, criar(1), 1)
    canal.basic_ack.assert_not_called()


def test_falha_final_nack(monkeypatch):
    monkeypatch.setattr(mensageria, 'enviar', Mock())
    canal = Mock()
    identificador = criar(3)
    for tentativa in range(1, 4):
        entregar(canal, identificador, tentativa)
    canal.basic_nack.assert_called_once_with(delivery_tag=1, requeue=False)
    assert processamentos.consultar(identificador)['estado'] == 'falhou'


def test_mensagem_invalida():
    canal = Mock()
    worker.receber(canal, SimpleNamespace(delivery_tag=1), None, b'null')
    canal.basic_nack.assert_called_once_with(delivery_tag=1, requeue=False)
