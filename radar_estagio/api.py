"""API do radar (FastAPI): a parte em regra, sem LLM.

As rotas chamam direto as mesmas funções que o agente usa pelo servidor MCP (tools.py, nota.py, banco.py): nada de regra
duplicada, e nenhuma rota chama a SerpApi. O Gemini só entra se você pedir as evidências do currículo na análise
(evidencias=true). O que precisa de leitura de texto ou de busca continua no chat.

Rodar (da raiz do projeto): uvicorn radar_estagio.api:app --reload
Documentação das rotas, para testar clicando: http://localhost:8000/docs
"""
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, HTTPException, Query
from pydantic import BaseModel, StringConstraints

from .tools import _compatibilidade_do_texto, analisar_vaga, carregar_perfil, listar_vagas_salvas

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


TextoObrigatorio = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]  # vazio ou só espaços: 422


class VagaParaAnalisar(BaseModel):
    titulo: TextoObrigatorio
    descricao: TextoObrigatorio


class Evidencia(BaseModel):
    texto: str
    similaridade: float


class Analise(BaseModel):
    compatibilidade: Compatibilidade
    evidencias: list[Evidencia] | None = None  # só com ?evidencias=true, e só se a busca no currículo funcionou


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


@rotas.post("/vagas/analisar", response_model=Analise)
def analisar(vaga: VagaParaAnalisar, evidencias: bool = False) -> dict:
    """Nota de uma vaga colada (título e descrição): o que você já tem, o que está em estudo, as lacunas e os avisos.
    Não salva nada. Sem `evidencias`, é só regra e não chama o Gemini. Com `evidencias=true`, traz também os trechos
    do currículo mais parecidos com a vaga (RAG), o que gasta 1 chamada de embedding do Gemini."""
    if evidencias:
        resultado = analisar_vaga(vaga.titulo, vaga.descricao)  # a mesma tool do agente: nota + RAG
        if resultado["status"] != "success":
            raise HTTPException(status_code=503, detail=resultado["error_message"])
        return resultado

    perfil = carregar_perfil()
    if perfil["status"] != "success":
        raise HTTPException(status_code=503, detail=perfil["error_message"])
    return {"compatibilidade": _compatibilidade_do_texto(vaga.titulo, vaga.descricao, perfil["perfil"])}


app = FastAPI(title="Radar de Estágio",
              description="A parte em regra do radar: vagas salvas e nota, sem LLM (as evidências do currículo são opcionais).")
app.include_router(rotas)
