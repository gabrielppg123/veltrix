import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def configuracao(nome, padrao=None):
    if nome in os.environ:
        return os.environ[nome]
    arquivo = RAIZ / '.env'
    if arquivo.exists():
        for linha in arquivo.read_text(encoding='utf-8-sig').splitlines():
            chave, separador, valor = linha.partition('=')
            if separador and chave.strip() == nome:
                return valor.strip()
    return padrao
