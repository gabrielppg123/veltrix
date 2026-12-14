"""Smoke test com API, worker e RabbitMQ reais; executar da raiz como modulo."""
import time

import httpx

from app import mensageria

BASE = 'http://127.0.0.1:8095'


def esperar(identificador, condicao):
    fim = time.monotonic() + 45
    while time.monotonic() < fim:
        resposta = httpx.get(f'{BASE}/processamentos/{identificador}', timeout=5)
        resposta.raise_for_status()
        dados = resposta.json()
        if condicao(dados):
            return dados
        time.sleep(0.5)
    raise AssertionError(f'Prazo excedido para {identificador}: {dados}')


def solicitar(falhas=0):
    resposta = httpx.post(f'{BASE}/processamentos', json={
        'valores': [10000, 20000, 3050], 'falhas_simuladas': falhas}, timeout=20)
    assert resposta.status_code == 202, resposta.text
    return resposta.json()['id']


def main():
    with mensageria.conectar() as canal:
        antes = canal.queue_declare(queue=mensageria.DLQ, passive=True).method.message_count
    identificador = solicitar()
    dados = esperar(identificador, lambda d: d['estado'] == 'concluido')
    assert dados['tentativas'] == 1 and dados['resultado']['total_centavos'] == 33050
    print('OK: publicacao confirmada, consumo, resultado persistido e ACK')
    mensageria.publicar(identificador)
    dados = esperar(identificador, lambda d: d['duplicatas'] >= 1)
    assert dados['tentativas'] == 1 and dados['resultado']['total_centavos'] == 33050
    print('OK: mensagem duplicada sem novo processamento do resultado')
    dados = esperar(solicitar(1), lambda d: d['estado'] == 'concluido')
    assert dados['tentativas'] == 2
    print('OK: retry com TTL e recuperacao na segunda tentativa')
    dados = esperar(solicitar(3), lambda d: d['estado'] == 'falhou')
    assert dados['tentativas'] == 3
    fim = time.monotonic() + 15
    while time.monotonic() < fim:
        with mensageria.conectar() as canal:
            depois = canal.queue_declare(queue=mensageria.DLQ, passive=True).method.message_count
        if depois > antes:
            break
        time.sleep(0.5)
    else:
        raise AssertionError('Mensagem nao chegou a DLQ.')
    print('OK: tres tentativas, NACK sem requeue e mensagem na DLQ')
    print('Veltrix: 4 cenarios de mensageria aprovados. Dados ficticios preservados.')


if __name__ == '__main__':
    main()
