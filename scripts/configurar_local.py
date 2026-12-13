from pathlib import Path
from secrets import token_hex

arquivo = Path(__file__).resolve().parents[1] / '.env'
texto = arquivo.read_text(encoding='utf-8-sig') if arquivo.exists() else ''
chaves = {linha.partition('=')[0].strip() for linha in texto.splitlines() if '=' in linha and not linha.lstrip().startswith('#')}
valores = {'RABBITMQ_DEFAULT_USER': 'veltrix', 'RABBITMQ_DEFAULT_PASS': token_hex(24),
           'POSTGRES_USER': 'veltrix', 'POSTGRES_DB': 'veltrix', 'POSTGRES_PASSWORD': token_hex(24)}
novas = [f'{chave}={valor}' for chave, valor in valores.items() if chave not in chaves]
if novas:
    with arquivo.open('a', encoding='utf-8') as destino:
        if texto and not texto.endswith('\n'):
            destino.write('\n')
        destino.write('\n'.join(novas) + '\n')
print('.env configurado. Credenciais existentes preservadas e nao exibidas.')
