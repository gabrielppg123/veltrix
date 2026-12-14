import logging

from fastapi import FastAPI, HTTPException

from app import credora, mensageria, processamentos, web
from app.processamentos import Plataforma, Processamento, Saude, Solicitacao

app = FastAPI(title='Veltrix', description='Data Intelligence & Integration Platform', version='0.4.0')
log = logging.getLogger('veltrix.api')
app.include_router(web.router)
app.mount('/static', web.arquivos, name='static')


@app.get('/', tags=['Plataforma'], response_model=Plataforma)
def consultar_plataforma():
    return {'nome': 'Veltrix', 'versao': app.version, 'descricao': app.description}


@app.get('/health', tags=['Monitoramento'], response_model=Saude)
def consultar_saude():
    return {'status': 'UP'}


@app.post('/processamentos', tags=['Processamentos'], response_model=Processamento, status_code=202)
def solicitar_processamento(solicitacao: Solicitacao):
    return enfileirar(solicitacao)


def enfileirar(solicitacao: Solicitacao, fonte: str = "manual"):
    try:
        identificador = processamentos.criar(solicitacao, fonte)
    except ValueError as erro:
        raise HTTPException(status_code=422, detail=str(erro)) from erro
    try:
        mensageria.publicar(identificador)
    except Exception as erro:
        processamentos.publicacao_incerta(identificador)
        log.warning('Publicacao nao confirmada: %s', type(erro).__name__)
        raise HTTPException(status_code=503, detail={'id': identificador, 'mensagem': 'Publicacao nao confirmada'}) from erro
    return processamentos.consultar(identificador)


@app.get('/processamentos/{identificador}', tags=['Processamentos'], response_model=Processamento)
def consultar_processamento(identificador: str):
    resultado = processamentos.consultar(identificador)
    if resultado is None:
        raise HTTPException(status_code=404, detail='Processamento nao encontrado')
    return resultado


@app.post('/integracoes/credora/recebiveis', tags=['Integracoes'], response_model=Processamento, status_code=202)
def importar_recebiveis():
    try:
        valores = credora.consultar_saldos()
    except credora.IntegracaoIndisponivel as erro:
        raise HTTPException(status_code=502, detail=str(erro)) from erro
    return enfileirar(Solicitacao(valores=valores), fonte='credora')
