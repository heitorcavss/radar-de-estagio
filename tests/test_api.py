import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from radar_estagio import api, banco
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


def test_a_raiz_entrega_a_tela(cliente):
    resposta = cliente.get("/")
    assert resposta.status_code == 200
    assert "text/html" in resposta.headers["content-type"]


def test_rotas_do_agente_estao_no_mesmo_servidor(cliente):
    # /list-apps é do ADK e não chama o Gemini: se o agente foi montado, ele aparece aqui
    resposta = cliente.get("/list-apps")
    assert resposta.status_code == 200
    assert "radar_estagio" in resposta.json()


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


# POST /vagas/analisar: perfil falso (o mesmo jeito do test_nota.py), para a nota não mudar quando o currículo mudar.
PERFIL = {
    "formacao": {"periodo_atual": 4, "conclusao_prevista": "2029-06"},
    "habilidades": {"linguagens": ["Python", "SQL"], "ferramentas": ["Git"]},
    "habilidades_parciais": ["Django"],
    "projetos": [{"tecnologias": ["FastAPI"]}],
}


@pytest.fixture
def perfil_falso(monkeypatch):
    monkeypatch.setattr(api, "carregar_perfil", lambda: {"status": "success", "perfil": PERFIL})


def test_analisa_vaga_colada(cliente, perfil_falso):
    vaga = {"titulo": "Estágio em IA", "descricao": "Requisitos: Python, FastAPI e Docker."}
    resposta = cliente.post("/vagas/analisar", json=vaga)
    assert resposta.status_code == 200
    compatibilidade = resposta.json()["compatibilidade"]
    assert compatibilidade["lacunas"] == ["docker"]
    assert "fastapi" in compatibilidade["voce_ja_tem"]
    assert 0 < compatibilidade["nota"] < 100


def test_analise_sem_evidencias_nao_chama_o_rag(cliente, perfil_falso, monkeypatch):
    # a analisar_vaga é a que chama o RAG (Gemini); sem evidencias=true ela não pode ser usada
    def nao_pode(*args, **kwargs):
        raise AssertionError("chamou o RAG sem pedir evidências")

    monkeypatch.setattr(api, "analisar_vaga", nao_pode)
    resposta = cliente.post("/vagas/analisar", json={"titulo": "Estágio em IA", "descricao": "Python."})
    assert resposta.status_code == 200
    assert resposta.json()["evidencias"] is None


def test_analise_com_evidencias_traz_os_trechos_do_curriculo(cliente, monkeypatch):
    falso = {"status": "success", "compatibilidade": {"nota": 80, "voce_ja_tem": ["Python"], "em_estudo": [],
                                                       "lacunas": [], "atencao": [], "sem_requisitos_claros": False},
             "evidencias": [{"texto": "Projeto Radar de Estágio...", "similaridade": 0.74}]}
    monkeypatch.setattr(api, "analisar_vaga", lambda titulo, descricao: falso)
    resposta = cliente.post("/vagas/analisar", params={"evidencias": True},
                            json={"titulo": "Estágio em IA", "descricao": "Python."})
    assert resposta.status_code == 200
    assert resposta.json()["evidencias"] == [{"texto": "Projeto Radar de Estágio...", "similaridade": 0.74}]


@pytest.mark.parametrize("vaga", [
    {"titulo": "", "descricao": "Python."},
    {"titulo": "   ", "descricao": "Python."},
    {"titulo": "Estágio em IA"},
    {"descricao": "Python."},
])
def test_vaga_sem_titulo_ou_descricao_da_422(cliente, perfil_falso, vaga):
    assert cliente.post("/vagas/analisar", json=vaga).status_code == 422


def test_perfil_ilegivel_da_503(cliente, monkeypatch):
    monkeypatch.setattr(api, "carregar_perfil", lambda: {"status": "error", "error_message": "perfil.json não encontrado."})
    resposta = cliente.post("/vagas/analisar", json={"titulo": "Estágio em IA", "descricao": "Python."})
    assert resposta.status_code == 503
