import json
from contextlib import contextmanager

from app.config import configuracao

EXCHANGE = 'veltrix.eventos'
FILA = 'veltrix.processamentos'
RETRY = 'veltrix.retry'
DLQ = 'veltrix.dlq'
ROTA = 'processamento.solicitado'
ROTA_RETRY = 'processamento.retry'
ROTA_DLQ = 'processamento.falhou'


def declarar(canal):
    canal.exchange_declare(exchange=EXCHANGE, exchange_type='direct', durable=True)
    canal.queue_declare(queue=FILA, durable=True, arguments={
        'x-dead-letter-exchange': EXCHANGE, 'x-dead-letter-routing-key': ROTA_DLQ})
    canal.queue_declare(queue=RETRY, durable=True, arguments={
        'x-message-ttl': 3000, 'x-dead-letter-exchange': EXCHANGE,
        'x-dead-letter-routing-key': ROTA})
    canal.queue_declare(queue=DLQ, durable=True)
    for fila, rota in ((FILA, ROTA), (RETRY, ROTA_RETRY), (DLQ, ROTA_DLQ)):
        canal.queue_bind(queue=fila, exchange=EXCHANGE, routing_key=rota)
    canal.confirm_delivery()


@contextmanager
def conectar():
    import pika
    senha = configuracao('RABBITMQ_DEFAULT_PASS')
    if not senha:
        raise RuntimeError('Configure o .env local antes de usar o RabbitMQ.')
    parametros = pika.ConnectionParameters(
        host=configuracao('RABBITMQ_HOST', '127.0.0.1'),
        port=int(configuracao('RABBITMQ_PORT', '5673')),
        credentials=pika.PlainCredentials(configuracao('RABBITMQ_DEFAULT_USER', 'veltrix'), senha),
        heartbeat=30, blocked_connection_timeout=10, socket_timeout=5,
        connection_attempts=1)
    conexao = pika.BlockingConnection(parametros)
    try:
        canal = conexao.channel()
        declarar(canal)
        yield canal
    finally:
        if conexao.is_open:
            conexao.close()


def enviar(canal, identificador, tentativa=1, rota=ROTA):
    import pika
    canal.basic_publish(exchange=EXCHANGE, routing_key=rota, mandatory=True,
        body=json.dumps({'id': identificador, 'tentativa': tentativa}).encode(),
        properties=pika.BasicProperties(content_type='application/json', delivery_mode=2,
                                        message_id=identificador))


def publicar(identificador):
    with conectar() as canal:
        enviar(canal, identificador)
