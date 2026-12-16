from radar_estagio.nota import NOTA_MAX_ELIMINATORIA, NOTA_MAX_FORA_DO_OBJETIVO, avaliar_vagas, calcular_nota
from radar_estagio.tools import _detectar_area

# Perfil pequeno e falso, em vez do perfil.json: os testes não quebram quando o currículo for atualizado.
# Tem: Python, SQL, Git (habilidades) e FastAPI (de um projeto). Em estudo: Django. Não tem: Docker, Flask.
PERFIL = {
    "formacao": {"periodo_atual": 4, "conclusao_prevista": "2029-06"},
    "habilidades": {"linguagens": ["Python", "SQL"], "ferramentas": ["Git"]},
    "habilidades_parciais": ["Django"],
    "projetos": [{"tecnologias": ["FastAPI"]}],
}


def criar_vaga(descricao, titulo="Estágio em IA", linguagens=None, area="ia", cidade=None, modalidade=None):
    """Vaga no formato que a calcular_nota recebe. As linguagens vêm à parte (no radar, quem as acha é o tools.py)."""
    return {
        "titulo": titulo,
        "descricao": descricao,
        "linguagens": linguagens or [],
        "area": area,
        "cidade": cidade,
        "modalidade": modalidade,
    }


# Tecnologias: o que você tem, o que está em estudo e o que falta.

def test_vaga_que_pede_so_o_que_o_perfil_tem_tira_100():
    vaga = criar_vaga("Requisitos: FastAPI e Git.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["nota"] == 100
    assert resultado["lacunas"] == []
    assert resultado["em_estudo"] == []


def test_tecnologia_que_o_perfil_nao_tem_vira_lacuna():
    vaga = criar_vaga("Requisitos: FastAPI e Docker.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["lacunas"] == ["docker"]
    assert resultado["nota"] < 100


def test_tecnologia_de_projeto_conta_como_ja_tem():
    # FastAPI não está nas habilidades do PERFIL, só num projeto.
    vaga = criar_vaga("Requisitos: FastAPI.", linguagens=["Python"])
    assert "fastapi" in calcular_nota(vaga, PERFIL)["voce_ja_tem"]


def test_habilidade_em_estudo_vale_menos_que_ter_e_mais_que_faltar():
    tem = calcular_nota(criar_vaga("Requisitos: Git.", linguagens=["Python"]), PERFIL)
    em_estudo = calcular_nota(criar_vaga("Requisitos: Django.", linguagens=["Python"]), PERFIL)
    falta = calcular_nota(criar_vaga("Requisitos: Flask.", linguagens=["Python"]), PERFIL)
    assert em_estudo["em_estudo"] == ["django"]
    assert falta["nota"] < em_estudo["nota"] < tem["nota"]


def test_sql_server_nao_conta_como_sql():
    vaga = criar_vaga("Requisitos: SQL Server.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["lacunas"] == ["sql server"]
    assert "sql" not in resultado["voce_ja_tem"]


def test_banco_de_dados_conta_como_sql():
    vaga = criar_vaga("Conhecimento em banco de dados.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["voce_ja_tem"] == ["Python", 'sql ("banco de dados")']


def test_lista_de_cursos_aceitos_nao_vira_requisito():
    # "cursando" seguido de 4 vírgulas ou mais é a lista de cursos: o "Machine Learning" ali não é requisito.
    vaga = criar_vaga(
        "Cursando Ciência da Computação, Engenharia de Software, Sistemas de Informação, ADS, Machine Learning.",
        linguagens=["Python"],
    )
    assert "machine learning" not in calcular_nota(vaga, PERFIL)["lacunas"]


def test_vaga_sem_tecnologia_reconhecida_e_marcada():
    vaga = criar_vaga("Venha fazer parte do nosso time!")
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["sem_requisitos_claros"] is True
    assert resultado["nota"] < 100


def test_vaga_sem_requisitos_fica_entre_a_que_cobre_tudo_e_a_que_so_tem_lacunas():
    # Sem informação a parte das tecnologias fica no meio: não é tratada como boa nem como ruim.
    sem_requisitos = calcular_nota(criar_vaga("Venha fazer parte do nosso time!"), PERFIL)
    cobre_tudo = calcular_nota(criar_vaga("Requisitos: FastAPI e Git.", linguagens=["Python"]), PERFIL)
    so_lacunas = calcular_nota(criar_vaga("Requisitos: Flask, Docker e Kubernetes."), PERFIL)
    assert so_lacunas["nota"] < sem_requisitos["nota"] < cobre_tudo["nota"]


# Área e tetos da nota.

def test_dados_e_ia_valem_o_mesmo_e_mais_que_backend():
    # Objetivo de 12/2026: dados e IA contam como uma coisa só; backend ainda conta, mas menos.
    ia = calcular_nota(criar_vaga("Requisitos: Git.", linguagens=["Python"], area="ia"), PERFIL)
    dados = calcular_nota(criar_vaga("Requisitos: Git.", linguagens=["Python"], area="dados"), PERFIL)
    backend = calcular_nota(criar_vaga("Requisitos: Git.", linguagens=["Python"], area="backend"), PERFIL)
    assert dados["nota"] == ia["nota"]
    assert backend["nota"] < dados["nota"]


def test_vaga_de_suporte_fica_no_teto_de_fora_do_objetivo():
    vaga = criar_vaga("Requisitos: FastAPI e Git.", titulo="Estágio em Suporte de TI", linguagens=["Python"], area=None)
    assert calcular_nota(vaga, PERFIL)["nota"] <= NOTA_MAX_FORA_DO_OBJETIVO


def test_vaga_de_redes_de_computadores_fica_no_teto_de_fora_do_objetivo():
    vaga = criar_vaga("Requisitos: FastAPI e Git.", titulo="Estágio em Redes de Computadores", linguagens=["Python"], area=None)
    assert calcular_nota(vaga, PERFIL)["nota"] <= NOTA_MAX_FORA_DO_OBJETIVO


def test_redes_neurais_nao_e_fora_do_objetivo():
    vaga = criar_vaga("Requisitos: FastAPI e Git.", titulo="Estágio em Redes Neurais", linguagens=["Python"])
    assert calcular_nota(vaga, PERFIL)["nota"] > NOTA_MAX_FORA_DO_OBJETIVO


def test_visao_computacional_no_titulo_e_area_de_ia():
    assert _detectar_area("Estágio em Desenvolvimento de Software - Foco em Visão Computacional") == "ia"


def test_periodo_acima_do_atual_avisa_e_limita_a_nota():
    vaga = criar_vaga("A partir do 6º período. Requisitos: FastAPI e Git.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["atencao"] == ["exige 6º período (você está no 4º)"]
    assert resultado["nota"] <= NOTA_MAX_ELIMINATORIA


def test_periodo_que_o_perfil_ja_cumpre_nao_avisa():
    vaga = criar_vaga("A partir do 3º período. Requisitos: FastAPI e Git.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["atencao"] == []
    assert resultado["nota"] == 100


def test_graduacao_concluida_avisa_e_limita_a_nota():
    vaga = criar_vaga("Exige graduação concluída. Requisitos: FastAPI e Git.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["atencao"] == ["exige graduação concluída"]
    assert resultado["nota"] <= NOTA_MAX_ELIMINATORIA


def test_formatura_exigida_antes_da_do_perfil_corta_a_vaga():
    vaga = criar_vaga("Previsão de conclusão até dezembro de 2028. Requisitos: FastAPI e Git.", linguagens=["Python"])
    resultado = calcular_nota(vaga, PERFIL)
    assert resultado["atencao"] == ["exige formatura até 12/2028 (a sua é 06/2029)"]
    assert resultado["nota"] <= NOTA_MAX_ELIMINATORIA


def test_formatura_exigida_com_mes_em_numero():
    vaga = criar_vaga("Finalização em até 12/2028.", linguagens=["Python"])
    assert calcular_nota(vaga, PERFIL)["atencao"] == ["exige formatura até 12/2028 (a sua é 06/2029)"]


def test_formatura_exigida_depois_da_do_perfil_nao_avisa():
    vaga = criar_vaga("Previsão de conclusão até dezembro de 2029. Requisitos: FastAPI e Git.", linguagens=["Python"])
    assert calcular_nota(vaga, PERFIL)["atencao"] == []


def test_formatura_a_partir_de_uma_data_nao_e_corte():
    # "a partir de" pede formar DEPOIS da data: quem forma em 2029 pode.
    vaga = criar_vaga("Formação prevista a partir de julho de 2028. Requisitos: FastAPI e Git.", linguagens=["Python"])
    assert calcular_nota(vaga, PERFIL)["atencao"] == []


# Cidade e modalidade: só avisam, não mexem na nota.

def test_presencial_fora_de_goiania_avisa_sem_mudar_a_nota():
    em_goiania = calcular_nota(criar_vaga("Requisitos: Git.", linguagens=["Python"]), PERFIL)
    em_recife = calcular_nota(
        criar_vaga("Requisitos: Git.", linguagens=["Python"], cidade="Recife", modalidade="presencial"), PERFIL
    )
    assert em_recife["atencao"] == ["vaga presencial em Recife, fora de Goiânia"]
    assert em_recife["nota"] == em_goiania["nota"]


def test_remota_fora_de_goiania_nao_avisa():
    vaga = criar_vaga("Requisitos: Git.", linguagens=["Python"], cidade="Recife", modalidade="remoto")
    assert calcular_nota(vaga, PERFIL)["atencao"] == []


# avaliar_vagas: põe a nota em cada vaga e ordena.

def test_avaliar_vagas_ordena_da_maior_nota_para_a_menor():
    pior = criar_vaga("Requisitos: Docker, Flask e Kubernetes.", titulo="Vaga pior")
    melhor = criar_vaga("Requisitos: FastAPI e Git.", titulo="Vaga melhor", linguagens=["Python"])
    vagas = [pior, melhor]
    avaliar_vagas(vagas, PERFIL)
    assert [v["titulo"] for v in vagas] == ["Vaga melhor", "Vaga pior"]
    assert "compatibilidade" in vagas[0]
