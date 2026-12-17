"""API do radar (FastAPI): a parte em regra, sem LLM.

As rotas chamam direto as mesmas funções que o agente usa pelo servidor MCP (tools.py, nota.py, banco.py): nada de regra
duplicada, e nenhuma rota chama o Gemini nem a SerpApi. O que precisa de leitura de texto ou de busca continua no chat.

Rodar (da raiz do projeto): uvicorn radar_estagio.api:app --reload
Documentação das rotas, para testar clicando: http://localhost:8000/docs
"""
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, FastAPI, HTTPException, Query
from pydantic import BaseModel

from .tools import listar_vagas_salvas

Area = Literal["backend", "frontend", "mobile", "ia", "dados", "cloud_devops", "ciberseguranca", "suporte_hardware"]
Modalidade = Literal["remoto", "híbrido", "presencial"]


class Compatibilidade(BaseModel):
    nota: int
    voce_ja_tem: list[str]
    em_estudo: list[str]
    lacunas: list[str]
    atencao: list[str]
    sem_requisitos_claros: bool


class VagaSalva(BaseModel):
    titulo: str
    empresa: str | None
    cidade: str | None
    modalidade: str | None
    area: str | None
    linguagens: list[str] | None
    descricao: str | None
    url: str | None
    primeira_vez_em: datetime
    compatibilidade: Compatibilidade | None = None  # sem nota só se o perfil.json não puder ser lido


class ListaDeVagas(BaseModel):
    numero_vagas: int
    vagas: list[VagaSalva]


rotas = APIRouter()


@rotas.get("/saude")
def saude() -> dict:
    """Diz se o servidor está de pé."""
    return {"status": "ok"}


@rotas.get("/vagas", response_model=ListaDeVagas)
def vagas_salvas(area: Area | None = None, modalidade: Modalidade | None = None,
                 limite: int = Query(20, ge=1, le=100)) -> dict:
    """Vagas que a busca já encontrou e salvou, com a nota de compatibilidade: as `limite` mais recentes,
    ordenadas da maior nota para a menor. Lê só o banco: não faz busca nova nem chama o Gemini."""
    resultado = listar_vagas_salvas(area, modalidade, limite)
    if resultado["status"] != "success":
        raise HTTPException(status_code=503, detail=resultado["error_message"])
    return resultado


app = FastAPI(title="Radar de Estágio", description="A parte em regra do radar: vagas salvas e nota, sem LLM.")
app.include_router(rotas)
