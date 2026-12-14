from getpass import getpass
from pathlib import Path

arquivo = Path(__file__).resolve().parents[1] / '.env'
if not arquivo.exists():
    raise SystemExit('Execute scripts/configurar_local.py primeiro.')
senha = getpass('Senha do usuario consulta da Credora: ')
if not senha or '\n' in senha or '\r' in senha or senha != senha.strip():
    raise SystemExit('Senha vazia ou invalida.')
linhas = [linha for linha in arquivo.read_text(encoding='utf-8-sig').splitlines()
          if linha.partition('=')[0].strip() != 'CREDORA_CONSULTA_PASSWORD']
# Evita interpolacao do Compose para senhas contendo $, # ou aspas.
# O laboratorio Credora usa uma senha simples sem esses caracteres.
if any(c in senha for c in "#$\"'"):
    raise SystemExit('Para este laboratorio use uma senha sem #, $, ou aspas.')
linhas.append('CREDORA_CONSULTA_PASSWORD=' + senha)
arquivo.write_text('\n'.join(linhas) + '\n', encoding='utf-8')
print('Credencial local configurada. Valor nao exibido.')
