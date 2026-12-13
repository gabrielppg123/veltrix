import json
import logging
import time
from uuid import UUID

from app import mensageria, processamentos

log = logging.getLogger('veltrix.worker')


def receber(canal, metodo, propriedades, corpo):
    tag = metodo.delivery_tag
    try:
        dados = json.loads(corpo)
        identificador = str(UUID(dados['id']))
        tentativa = dados['tentativa']
        if type(tentativa) is not int or not 1 <= tentativa <= processamentos.MAX_TENTATIVAS:
            raise ValueError('Tentativa invalida')
    except (ValueError, TypeError, KeyError, AttributeError):
        canal.basic_nack(delivery_tag=tag, requeue=False)
        return
    # Erro de infraestrutura propaga: a conexao fecha e a mensagem sem ACK retorna a fila.
    acao = processamentos.executar(identificador, tentativa)
    if acao == 'retry':
        mensageria.enviar(canal, identificador, tentativa + 1, mensageria.ROTA_RETRY)
    if acao in ('rejeitar', 'invalida'):
        canal.basic_nack(delivery_tag=tag, requeue=False)
    else:
        canal.basic_ack(delivery_tag=tag)
    log.info('id=%s tentativa=%s acao=%s', identificador, tentativa, acao)


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    logging.getLogger('pika').setLevel(logging.WARNING)
    while True:
        try:
            with mensageria.conectar() as canal:
                canal.basic_qos(prefetch_count=1)
                canal.basic_consume(queue=mensageria.FILA, on_message_callback=receber, auto_ack=False)
                log.info('Worker aguardando mensagens.')
                canal.start_consuming()
        except KeyboardInterrupt:
            return
        except Exception as erro:
            log.warning('Conexao/processamento interrompido (%s); reconectando.', type(erro).__name__)
            time.sleep(3)


if __name__ == '__main__':
    main()
