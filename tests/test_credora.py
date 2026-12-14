from decimal import Decimal
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app import credora, mensageria, persistencia, processamentos
from app.main import app


def dados():
    return [{'parcela': {'id': 'a', 'saldo': Decimal('10.05')}},
            {'parcela': {'id': 'b', 'saldo': Decimal('0.00')}}]


def test_conversao_precisa():
    assert credora.extrair_saldos(dados()) == [1005, 0]


@pytest.mark.parametrize('entrada', [[], [{'parcela': {'id': 'a', 'saldo': '1.001'}}],
    [{'parcela': {'id': 'a', 'saldo': '-1'}}], [dados()[0], dados()[0]], [{'parcela': {}}]])
def test_contrato_invalido(entrada):
    with pytest.raises(ValueError):
        credora.extrair_saldos(entrada)


def test_integracao_enfileira(tmp_path, monkeypatch):
    motor = create_engine('sqlite:///' + str(tmp_path / 'credora.sqlite3'))
    persistencia.metadados.create_all(motor)
    monkeypatch.setattr(persistencia, 'motor', lambda: motor)
    monkeypatch.setattr(credora, 'consultar_saldos', lambda: [1005, 0])
    publicar = Mock()
    monkeypatch.setattr(mensageria, 'publicar', publicar)
    try:
        resposta = TestClient(app).post('/integracoes/credora/recebiveis')
        assert resposta.status_code == 202
        resultado = resposta.json()
        assert resultado['fonte'] == 'credora'
        publicar.assert_called_once_with(resultado['id'])
        assert processamentos.executar(resultado['id'], 1) == 'concluido'
        assert processamentos.consultar(resultado['id'])['resultado']['total_centavos'] == 1005
    finally:
        motor.dispose()


def test_integracao_indisponivel(monkeypatch):
    monkeypatch.setattr(credora, 'consultar_saldos', Mock(side_effect=credora.IntegracaoIndisponivel('Falha')))
    publicar = Mock()
    monkeypatch.setattr(mensageria, 'publicar', publicar)
    assert TestClient(app).post('/integracoes/credora/recebiveis').status_code == 502
    publicar.assert_not_called()
