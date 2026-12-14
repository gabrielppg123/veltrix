import httpx
from sqlalchemy import text

from app import credora, persistencia, processamentos
from scripts.testar_mensageria import BASE, esperar


def main():
    with persistencia.motor().connect() as db:
        assert db.dialect.name == 'postgresql'
        print('OK: PostgreSQL conectado, versao:', db.execute(text('SHOW server_version')).scalar_one())
    valores = credora.consultar_saldos()
    esperado = processamentos.consolidar(valores)
    resposta = httpx.post(f'{BASE}/integracoes/credora/recebiveis', timeout=25)
    assert resposta.status_code == 202, resposta.status_code
    resultado = esperar(resposta.json()['id'], lambda d: d['estado'] == 'concluido')
    assert resultado['fonte'] == 'credora' and resultado['resultado'] == esperado
    with persistencia.motor().connect() as db:
        linha = db.execute(text('SELECT estado, fonte FROM processamento WHERE id=:id'), {'id': resultado['id']}).one()
        assert tuple(linha) == ('concluido', 'credora')
    print('OK: API Credora consultada com perfil de leitura, dados consolidados via RabbitMQ e persistidos no PostgreSQL.')
    print('Recebiveis:', esperado['quantidade'], '| Total em centavos:', esperado['total_centavos'])


if __name__ == '__main__':
    main()
