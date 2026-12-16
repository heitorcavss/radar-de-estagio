from radar_estagio.filtro import passa_no_filtro


def vaga_que_passa():
    """Vaga que deve passar em todas as regras. Cada teste muda só o campo que quer testar."""
    return {
        "area": "backend",
        "cidade": "Goiânia",
        "modalidade": "presencial",
        "linguagens": ["Python"],
    }


def test_backend_em_goiania_com_python_passa():
    assert passa_no_filtro(vaga_que_passa()) is True


def test_ciberseguranca_e_barrada():
    vaga = vaga_que_passa()
    vaga["area"] = "ciberseguranca"
    assert passa_no_filtro(vaga) is False


def test_frontend_e_barrada():
    vaga = vaga_que_passa()
    vaga["area"] = "frontend"
    assert passa_no_filtro(vaga) is False


# Campos "ti", "estagio" e "exige_experiencia": só barram com certeza (True/False);
# sem o campo, a vaga fica (é o caso da vaga_que_passa, que não tem nenhum dos três).

def test_sem_sinal_de_ti_e_barrada():
    vaga = vaga_que_passa()
    vaga["ti"] = False
    assert passa_no_filtro(vaga) is False


def test_sem_sinal_de_estagio_e_barrada():
    vaga = vaga_que_passa()
    vaga["estagio"] = False
    assert passa_no_filtro(vaga) is False


def test_vaga_que_exige_experiencia_e_barrada():
    vaga = vaga_que_passa()
    vaga["exige_experiencia"] = True
    assert passa_no_filtro(vaga) is False


# Cidade: Goiânia e Aparecida passam; fora delas, só remota.

def test_aparecida_de_goiania_passa():
    vaga = vaga_que_passa()
    vaga["cidade"] = "Aparecida de Goiânia"
    assert passa_no_filtro(vaga) is True


def test_presencial_fora_de_goiania_e_barrada():
    vaga = vaga_que_passa()
    vaga["cidade"] = "São Paulo"
    assert passa_no_filtro(vaga) is False


def test_remota_fora_de_goiania_passa():
    vaga = vaga_que_passa()
    vaga["cidade"] = "São Paulo"
    vaga["modalidade"] = "remoto"
    assert passa_no_filtro(vaga) is True


def test_fora_de_goiania_sem_modalidade_e_barrada():
    # A SerpApi só marca "remoto" ou nada. Sem modalidade, a vaga fora de Goiânia não é tratada como remota.
    vaga = vaga_que_passa()
    vaga["cidade"] = "São Paulo"
    vaga["modalidade"] = None
    assert passa_no_filtro(vaga) is False


def test_cidade_desconhecida_passa():
    vaga = vaga_que_passa()
    vaga["cidade"] = None
    assert passa_no_filtro(vaga) is True


# Linguagem: em área de programação (ou área desconhecida), precisa de Java, Python ou C, se a vaga citar linguagens.

def test_backend_so_com_javascript_e_barrada():
    vaga = vaga_que_passa()
    vaga["linguagens"] = ["JavaScript"]
    assert passa_no_filtro(vaga) is False


def test_backend_com_java_passa():
    vaga = vaga_que_passa()
    vaga["linguagens"] = ["Java"]
    assert passa_no_filtro(vaga) is True


def test_backend_com_javascript_e_python_passa():
    vaga = vaga_que_passa()
    vaga["linguagens"] = ["JavaScript", "Python"]
    assert passa_no_filtro(vaga) is True


def test_backend_sem_linguagem_citada_passa():
    vaga = vaga_que_passa()
    vaga["linguagens"] = []
    assert passa_no_filtro(vaga) is True


def test_area_desconhecida_so_com_javascript_e_barrada():
    vaga = vaga_que_passa()
    vaga["area"] = None
    vaga["linguagens"] = ["JavaScript"]
    assert passa_no_filtro(vaga) is False


def test_dados_so_com_javascript_passa():
    # Dados não é área de programação: a linguagem não elimina.
    vaga = vaga_que_passa()
    vaga["area"] = "dados"
    vaga["linguagens"] = ["JavaScript"]
    assert passa_no_filtro(vaga) is True


def test_linguagem_em_maiusculas_passa():
    vaga = vaga_que_passa()
    vaga["linguagens"] = ["PYTHON"]
    assert passa_no_filtro(vaga) is True
