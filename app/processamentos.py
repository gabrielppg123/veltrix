import json
from contextlib import contextmanager
from decimal import Decimal
from uuid import uuid4

from pydantic import BaseModel, Field
from sqlalchemy import text

from app import persistencia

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
    fonte: str = "manual"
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
    with persistencia.motor().begin() as db:
        yield db


def criar(solicitacao: Solicitacao, fonte: str = 'manual') -> str:
    consolidar(solicitacao.valores)
    identificador = str(uuid4())
    with conexao() as db:
        db.execute(text('INSERT INTO processamento(id, entrada, estado, fonte) VALUES (:id, :entrada, :estado, :fonte)'),
                   {'id': identificador, 'entrada': solicitacao.model_dump_json(), 'estado': 'na_fila', 'fonte': fonte})
    return identificador


def consultar(identificador):
    with conexao() as db:
        linha = db.execute(text('SELECT * FROM processamento WHERE id = :id'), {'id': identificador}).mappings().first()
    if linha is None:
        return None
    dados = dict(linha)
    dados['entrada'] = json.loads(dados['entrada'])
    dados['resultado'] = json.loads(dados['resultado']) if dados['resultado'] else None
    return dados


def publicacao_incerta(identificador):
    with conexao() as db:
        db.execute(text("UPDATE processamento SET estado='publicacao_incerta' WHERE id=:id AND estado='na_fila'"), {'id': identificador})


def executar(identificador: str, tentativa: int) -> str:
    """Bloqueia a linha ate o commit; confirma mensagem somente depois da persistencia."""
    with conexao() as db:
        consulta = 'SELECT * FROM processamento WHERE id=:id'
        if db.dialect.name == 'postgresql':
            consulta += ' FOR UPDATE'
        elif db.dialect.name == 'sqlite':
            db.exec_driver_sql('BEGIN IMMEDIATE')
        linha = db.execute(text(consulta), {'id': identificador}).mappings().first()
        if linha is None:
            return 'invalida'
        if linha['estado'] in ('concluido', 'falhou'):
            db.execute(text('UPDATE processamento SET duplicatas=duplicatas+1 WHERE id=:id'), {'id': identificador})
            return 'rejeitar' if linha['estado'] == 'falhou' and tentativa == MAX_TENTATIVAS else 'duplicada'
        if tentativa < linha['tentativas']:
            db.execute(text('UPDATE processamento SET duplicatas=duplicatas+1 WHERE id=:id'), {'id': identificador})
            return 'duplicada'
        if tentativa > linha['tentativas'] + 1:
            return 'invalida'
        entrada = json.loads(linha['entrada'])
        if tentativa <= entrada['falhas_simuladas']:
            estado = 'falhou' if tentativa == MAX_TENTATIVAS else 'aguardando_retry'
            db.execute(text('UPDATE processamento SET estado=:estado, tentativas=:tentativa, erro=:erro WHERE id=:id'),
                       {'estado': estado, 'tentativa': tentativa, 'erro': 'Falha simulada de integracao', 'id': identificador})
            return 'rejeitar' if estado == 'falhou' else 'retry'
        resultado = consolidar(entrada['valores'])
        db.execute(text("UPDATE processamento SET estado='concluido', tentativas=:tentativa, resultado=:resultado, erro=NULL WHERE id=:id"),
                   {'tentativa': tentativa, 'resultado': json.dumps(resultado), 'id': identificador})
        return 'concluido'
