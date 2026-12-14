"""Adaptador de leitura da API Credora. Somente valores, sem dados pessoais."""
import json
from decimal import Decimal, InvalidOperation

import httpx

from app.config import configuracao
from app.processamentos import consolidar


class IntegracaoIndisponivel(Exception):
    pass


def extrair_saldos(dados):
    if not isinstance(dados, list) or not 1 <= len(dados) <= 1000:
        raise ValueError('Esperada lista com 1 a 1000 recebiveis.')
    valores = []
    ids = set()
    for item in dados:
        try:
            parcela = item['parcela']
            identificador = parcela['id']
            if not isinstance(identificador, str) or not identificador or identificador in ids:
                raise ValueError('Parcela ausente ou duplicada.')
            ids.add(identificador)
            saldo = Decimal(str(parcela['saldo']))
            centavos = saldo * 100
            if not saldo.is_finite() or not 0 <= centavos <= 10**12 or centavos != centavos.to_integral_value():
                raise ValueError('Saldo invalido.')
            valores.append(int(centavos))
        except (KeyError, TypeError, InvalidOperation, OverflowError) as erro:
            raise ValueError('Contrato de recebiveis invalido.') from erro
    consolidar(valores)
    return valores


def consultar_saldos():
    senha = configuracao('CREDORA_CONSULTA_PASSWORD')
    if not senha:
        raise IntegracaoIndisponivel('Configure a credencial de consulta da Credora.')
    # URL fixa para o laboratorio local; nao aceitar URL fornecida pelo cliente da API.
    try:
        with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as cliente:
            resposta = cliente.get('http://127.0.0.1:8094/api/recebiveis',
                                   auth=('consulta', senha), headers={'Accept': 'application/json'})
            resposta.raise_for_status()
            return extrair_saldos(json.loads(resposta.content, parse_float=Decimal))
    except (httpx.HTTPError, ValueError, InvalidOperation) as erro:
        raise IntegracaoIndisponivel('Credora indisponivel ou resposta invalida.') from erro
