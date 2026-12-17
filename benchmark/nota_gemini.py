"""Pede ao Gemini uma nota de 0 a 100 para cada vaga do benchmark, com o mesmo critério que eu usei para dar as minhas.

Serve para comparar três notas na mesma vaga: a minha, a da regra (nota.py) e a de um modelo de linguagem. O Gemini
recebe o perfil.json, as minhas preferências (as mesmas que a regra tem em código) e a vaga; não vê a minha nota nem
a da regra.

Gasta 1 chamada da API do Gemini por vaga. As respostas ficam em benchmark/notas_gemini.json, que vai para o repo:
vaga que já tem resposta não é pedida de novo, e quem não tem chave consegue conferir o resultado.

Uso (da raiz do projeto):
    python -m benchmark.nota_gemini          # todas as vagas que ainda não têm nota do Gemini
    python -m benchmark.nota_gemini 24 25    # só essas (útil para testar antes de gastar com todas)
"""
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

from radar_estagio.tools import carregar_perfil

PASTA = Path(__file__).parent
CAMINHO_NOTAS = PASTA / "notas_gemini.json"
MODELO = "gemini-3.5-flash"  # o mesmo do agente
PAUSA_ENTRE_CHAMADAS = 1  # segundos

INSTRUCAO = """Você avalia vagas de estágio para uma pessoa específica. Dê uma nota de 0 a 100: o quanto a vaga combina \
com ela HOJE (o que a vaga pede e ela já sabe, e o quanto é da área que ela quer). Não é a chance de ser chamada.
Faixas: 80+ ela se candidataria já; 50-79 talvez; abaixo de 50 não combina.

Preferências dela:
- Quer dados e IA (contam como uma coisa só). Backend em Python ainda interessa, um pouco menos.
- Não quer suporte técnico, help desk, infraestrutura, redes de computadores nem vendas.
- Mora em Goiânia: aceita vaga em Goiânia ou Aparecida de Goiânia, ou remota.
- Se ela não pode se candidatar (exige período maior que o dela, graduação concluída, formatura antes da dela, \
presencial em outra cidade), a nota é 0: "se não posso me candidatar, corta".
- Habilidades em "habilidades_parciais" ela está estudando: contam pela metade.

Perfil dela (JSON):
{perfil}

Responda só com o JSON pedido. Em "motivo", uma frase curta em português."""

ESQUEMA = types.Schema(
    type=types.Type.OBJECT,
    properties={"nota": types.Schema(type=types.Type.INTEGER), "motivo": types.Schema(type=types.Type.STRING)},
    required=["nota", "motivo"],
)


def pedir_nota(cliente: genai.Client, instrucao: str, vaga: dict) -> dict:
    local = " · ".join(p for p in (vaga["cidade"], vaga["modalidade"]) if p) or "local não informado"
    texto = f"Vaga: {vaga['titulo']}\nEmpresa: {vaga['empresa'] or 'não informada'}\nLocal: {local}\n\n{vaga['descricao']}"
    resposta = cliente.models.generate_content(
        model=MODELO,
        contents=texto,
        config=types.GenerateContentConfig(system_instruction=instrucao, temperature=0,
                                           response_mime_type="application/json", response_schema=ESQUEMA),
    )
    resultado = json.loads(resposta.text)
    return {"nota": max(0, min(100, int(resultado["nota"]))), "motivo": resultado["motivo"].strip()}


def main() -> None:
    load_dotenv(PASTA.parent / "radar_estagio" / ".env")
    with open(PASTA / "vagas.json", encoding="utf-8") as f:
        vagas = json.load(f)
    notas = json.loads(CAMINHO_NOTAS.read_text(encoding="utf-8")) if CAMINHO_NOTAS.exists() else {}

    pedidas = {int(n) for n in sys.argv[1:]}
    faltam = [v for v in vagas if str(v["numero"]) not in notas and (not pedidas or v["numero"] in pedidas)]
    perfil = {k: v for k, v in carregar_perfil()["perfil"].items() if k != "fonte"}
    instrucao = INSTRUCAO.format(perfil=json.dumps(perfil, ensure_ascii=False, indent=2))
    cliente = genai.Client()  # numa variável: sem referência, o cliente é fechado antes de a chamada sair

    for i, vaga in enumerate(faltam, start=1):
        resultado = pedir_nota(cliente, instrucao, vaga)
        notas[str(vaga["numero"])] = resultado | {"modelo": MODELO}
        # grava a cada vaga: se cair no meio, o que já foi pago não se perde
        CAMINHO_NOTAS.write_text(json.dumps(notas, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{i}/{len(faltam)}] {vaga['numero']:>3}  {resultado['nota']:>3}  {vaga['titulo'][:50]}  ({resultado['motivo']})")
        time.sleep(PAUSA_ENTRE_CHAMADAS)
    print(f"{len(faltam)} vagas pedidas; {len(notas)} com nota do Gemini em {CAMINHO_NOTAS.name}.")


if __name__ == "__main__":
    main()
