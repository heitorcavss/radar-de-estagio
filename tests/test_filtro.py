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
