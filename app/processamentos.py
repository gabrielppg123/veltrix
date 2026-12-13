from contextlib import contextmanager
from pathlib import Path
import json
import sqlite3
from uuid import uuid4
from decimal import Decimal

from pydantic import BaseModel, Field
from app.config import RAIZ

BANCO = RAIZ / 'veltrix.sqlite3'
MAX_TENTATIVAS = 3


class Solicitacao(BaseModel):
    valores: list[int] = Field(min_length=1, max_length=1000, description='Valores em centavos, dados ficticios')
    falhas_simuladas: int = Field(default=0, ge=0, le=MAX_TENTATIVAS, description='Apenas laboratorio local')


class Plataforma(BaseModel):
    nome: str
    versao: str
    descricao: str


class Saude(BaseModel):
    status: str


class Processamento(BaseModel):
    id: str
    estado: str
    tentativas: int
    duplicatas: int
    resultado: dict | None = None
    erro: str | None = None


def consolidar(valores: list[int]) -> dict:
    if not valores or any(type(v) is not int or v < 0 or v > 10**12 for v in valores):
        raise ValueError('Valores invalidos: use centavos inteiros nao negativos.')
    return {'quantidade': len(valores), 'total_centavos': sum(valores),
            'media_centavos': str((Decimal(sum(valores)) / len(valores)).quantize(Decimal('0.01')))}


@contextmanager
def conexao():
    db = sqlite3.connect(BANCO, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        with db:
            db.execute('''CREATE TABLE IF NOT EXISTS processamento (
                id TEXT PRIMARY KEY, entrada TEXT NOT NULL, estado TEXT NOT NULL,
                tentativas INTEGER NOT NULL DEFAULT 0, duplicatas INTEGER NOT NULL DEFAULT 0,
                resultado TEXT, erro TEXT)''')
            yield db
    finally:
        db.close()


def criar(solicitacao: Solicitacao) -> str:
    consolidar(solicitacao.valores)
    identificador = str(uuid4())
    with conexao() as db:
        db.execute('INSERT INTO processamento(id, entrada, estado) VALUES (?, ?, ?)',
                   (identificador, solicitacao.model_dump_json(), 'na_fila'))
    return identificador


def consultar(identificador):
    with conexao() as db:
        linha = db.execute('SELECT * FROM processamento WHERE id = ?', (identificador,)).fetchone()
    if linha is None:
        return None
    dados = dict(linha)
    dados['entrada'] = json.loads(dados['entrada'])
    dados['resultado'] = json.loads(dados['resultado']) if dados['resultado'] else None
    return dados


def publicacao_incerta(identificador):
    with conexao() as db:
        db.execute("UPDATE processamento SET estado='publicacao_incerta' WHERE id=? AND estado='na_fila'", (identificador,))


def executar(identificador: str, tentativa: int) -> str:
    """Grava resultado e chave idempotente na mesma transacao SQLite.

    Um worker local; BEGIN IMMEDIATE impede dois resultados para o mesmo ID.
    Retorna a acao a executar no broker depois do commit.
    """
    with conexao() as db:
        db.execute('BEGIN IMMEDIATE')
        linha = db.execute('SELECT * FROM processamento WHERE id=?', (identificador,)).fetchone()
        if linha is None:
            return 'invalida'
        if linha['estado'] in ('concluido', 'falhou'):
            db.execute('UPDATE processamento SET duplicatas=duplicatas+1 WHERE id=?', (identificador,))
            # Uma falha final pode ser redeliverada antes do NACK original.
            return 'rejeitar' if linha['estado'] == 'falhou' and tentativa == MAX_TENTATIVAS else 'duplicada'
        if tentativa < linha['tentativas']:
            db.execute('UPDATE processamento SET duplicatas=duplicatas+1 WHERE id=?', (identificador,))
            return 'duplicada'
        if tentativa > linha['tentativas'] + 1:
            return 'invalida'
        entrada = json.loads(linha['entrada'])
        if tentativa <= entrada['falhas_simuladas']:
            estado = 'falhou' if tentativa == MAX_TENTATIVAS else 'aguardando_retry'
            db.execute('UPDATE processamento SET estado=?, tentativas=?, erro=? WHERE id=?',
                       (estado, tentativa, 'Falha simulada de integracao', identificador))
            return 'rejeitar' if estado == 'falhou' else 'retry'
        resultado = consolidar(entrada['valores'])
        db.execute("UPDATE processamento SET estado='concluido', tentativas=?, resultado=?, erro=NULL WHERE id=?",
                   (tentativa, json.dumps(resultado), identificador))
        return 'concluido'
