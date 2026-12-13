import logging
from fastapi import FastAPI, HTTPException

from app import mensageria, processamentos
from app.processamentos import Plataforma, Saude, Solicitacao, Processamento

app = FastAPI(title='Veltrix', description='Data Intelligence & Integration Platform', version='0.2.0')
log = logging.getLogger('veltrix.api')


@app.get('/', tags=['Plataforma'], response_model=Plataforma)
def consultar_plataforma():
    return {'nome': 'Veltrix', 'versao': app.version, 'descricao': app.description}


@app.get('/health', tags=['Monitoramento'], response_model=Saude)
def consultar_saude():
    return {'status': 'UP'}


@app.post('/processamentos', tags=['Processamentos'], response_model=Processamento, status_code=202)
def solicitar_processamento(solicitacao: Solicitacao):
    try:
        identificador = processamentos.criar(solicitacao)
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
