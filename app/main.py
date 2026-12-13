from fastapi import FastAPI

app = FastAPI(
    title="Veltrix",
    description="Data Intelligence & Integration Platform",
    version="0.1.0",
)


@app.get("/", tags=["Plataforma"])
def consultar_plataforma():
    return {
        "nome": "Veltrix",
        "versao": "0.1.0",
        "descricao": "Data Intelligence & Integration Platform",
    }


@app.get("/health", tags=["Monitoramento"])
def consultar_saude():
    return {"status": "UP"}
