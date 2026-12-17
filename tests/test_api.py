import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from radar_estagio import banco
from radar_estagio.api import app


def criar_vaga(titulo, area="dados", modalidade="remoto", cidade=None):
    return {"titulo": titulo, "empresa": "Empresa", "cidade": cidade, "modalidade": modalidade, "area": area,
            "linguagens": ["Python"], "descricao": "Requisitos: Python e SQL.", "url": "https://exemplo.com"}


@pytest.fixture
def cliente(monkeypatch):
    """Cliente da API com um banco em memória: os testes não tocam no radar_estagio.db."""
    # StaticPool: uma conexão só, senão cada conexão abriria um banco em memória vazio.
    # check_same_thread: o TestClient roda as rotas em outra thread.
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    banco.Base.metadata.create_all(engine)
    monkeypatch.setattr(banco, "Session", sessionmaker(bind=engine))
    banco.salvar_vagas([
        criar_vaga("Estágio em Dados"),
        criar_vaga("Estágio em Backend", area="backend", modalidade="presencial", cidade="Goiânia"),
        criar_vaga("Estágio em IA", area="ia"),
    ])
    return TestClient(app)


def test_saude(cliente):
    resposta = cliente.get("/saude")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}


def test_lista_as_vagas_salvas_com_nota(cliente):
    resposta = cliente.get("/vagas")
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["numero_vagas"] == 3
    assert all("nota" in vaga["compatibilidade"] for vaga in corpo["vagas"])


def test_vagas_vem_da_maior_nota_para_a_menor(cliente):
    notas = [vaga["compatibilidade"]["nota"] for vaga in cliente.get("/vagas").json()["vagas"]]
    assert notas == sorted(notas, reverse=True)


def test_filtra_por_area(cliente):
    vagas = cliente.get("/vagas", params={"area": "backend"}).json()["vagas"]
    assert [vaga["titulo"] for vaga in vagas] == ["Estágio em Backend"]


def test_filtra_por_modalidade(cliente):
    vagas = cliente.get("/vagas", params={"modalidade": "remoto"}).json()["vagas"]
    assert {vaga["titulo"] for vaga in vagas} == {"Estágio em Dados", "Estágio em IA"}


def test_limite_corta_a_lista(cliente):
    assert cliente.get("/vagas", params={"limite": 1}).json()["numero_vagas"] == 1


@pytest.mark.parametrize("params", [{"limite": 0}, {"limite": 101}, {"area": "astronauta"}, {"modalidade": "lua"}])
def test_parametro_invalido_da_422(cliente, params):
    assert cliente.get("/vagas", params=params).status_code == 422


def test_falha_no_banco_da_503(cliente, monkeypatch):
    def banco_fora(*args, **kwargs):
        raise SQLAlchemyError("banco fora")

    monkeypatch.setattr(banco, "consultar_vagas", banco_fora)
    resposta = cliente.get("/vagas")
    assert resposta.status_code == 503
    assert resposta.json()["detail"] == "Falha ao acessar o banco de vagas salvas."
