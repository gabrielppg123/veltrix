from pathlib import Path
from secrets import token_hex

arquivo = Path(__file__).resolve().parents[1] / '.env'
try:
    with arquivo.open('x', encoding='ascii') as destino:
        destino.write('RABBITMQ_DEFAULT_USER=veltrix\n')
        destino.write(f'RABBITMQ_DEFAULT_PASS={token_hex(24)}\n')
except FileExistsError:
    print('.env existente preservado.')
else:
    print('.env local criado. Credenciais nao exibidas.')
