"""Banco relacional: PostgreSQL em execucao, SQLite isolado nos testes."""
from functools import lru_cache

from sqlalchemy import Column, Integer, MetaData, Table, Text, create_engine
from sqlalchemy.engine import URL

from app.config import configuracao

metadados = MetaData()
processamento = Table(
    'processamento', metadados,
    Column('id', Text, primary_key=True),
    Column('entrada', Text, nullable=False),
    Column('fonte', Text, nullable=False, server_default='manual'),
    Column('estado', Text, nullable=False),
    Column('tentativas', Integer, nullable=False, server_default='0'),
    Column('duplicatas', Integer, nullable=False, server_default='0'),
    Column('resultado', Text), Column('erro', Text),
)


def url_banco():
    senha = configuracao('POSTGRES_PASSWORD')
    if not senha:
        raise RuntimeError('Execute scripts/configurar_local.py para configurar PostgreSQL.')
    return URL.create('postgresql+psycopg', username=configuracao('POSTGRES_USER', 'veltrix'),
                      password=senha, host=configuracao('POSTGRES_HOST', '127.0.0.1'),
                      port=int(configuracao('POSTGRES_PORT', '5433')),
                      database=configuracao('POSTGRES_DB', 'veltrix'))


@lru_cache(maxsize=1)
def motor():
    return create_engine(url_banco(), pool_pre_ping=True, hide_parameters=True,
                         connect_args={'connect_timeout': 5})
