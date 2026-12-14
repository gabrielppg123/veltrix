"""Interface local, separada do contrato REST da plataforma."""
import json
import logging
from decimal import Decimal
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import processamentos

RAIZ = Path(__file__).resolve().parent
router = APIRouter(include_in_schema=False)
arquivos = StaticFiles(directory=RAIZ / 'static')
templates = Jinja2Templates(directory=RAIZ / 'templates')
log = logging.getLogger('veltrix.web')
ESTADOS = {
    'na_fila': 'Na fila', 'aguardando_retry': 'Aguardando retry',
    'concluido': 'Concluído', 'falhou': 'Falhou',
    'publicacao_incerta': 'Publicação incerta',
}


def moeda(centavos):
    valor = f'{Decimal(str(centavos)) / 100:,.2f}'
    return 'R$ ' + valor.replace(',', '_').replace('.', ',').replace('_', '.')


templates.env.filters['moeda'] = moeda


def carregar(fonte):
    filtro = ' WHERE fonte = :fonte' if fonte else ''
    parametros = {'fonte': fonte} if fonte else {}
    with processamentos.conexao() as db:
        contagens = dict(db.execute(text('SELECT estado, COUNT(*) FROM processamento' + filtro + ' GROUP BY estado'), parametros).all())
        registros = db.execute(text('SELECT id, fonte, estado, tentativas, duplicatas, resultado FROM processamento' + filtro + ' ORDER BY id LIMIT 50'), parametros).mappings().all()
    linhas = []
    for registro in registros:
        linha = dict(registro)
        linha['resultado'] = json.loads(linha['resultado']) if linha['resultado'] else None
        linhas.append(linha)
    total = sum(contagens.values())
    concluido = contagens.get('concluido', 0)
    atencao = contagens.get('falhou', 0) + contagens.get('publicacao_incerta', 0)
    return {'total': total, 'concluido': concluido, 'atencao': atencao,
            'pendente': total - concluido - atencao, 'linhas': linhas,
            'contagens': contagens}


@router.get('/dashboard')
def dashboard(request: Request, fonte: str = ''):
    fonte = fonte if fonte in ('manual', 'credora') else ''
    erro = False
    try:
        dados = carregar(fonte)
    except (SQLAlchemyError, RuntimeError):
        log.warning('Banco indisponível para o dashboard.')
        dados = {'total': 0, 'concluido': 0, 'atencao': 0, 'pendente': 0, 'linhas': [], 'contagens': {}}
        erro = True
    return templates.TemplateResponse(request=request, name='dashboard.html',
        context={'dados': dados, 'fonte': fonte, 'estados': ESTADOS, 'erro': erro},
        status_code=503 if erro else 200)
