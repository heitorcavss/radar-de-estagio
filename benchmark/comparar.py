"""Compara a nota do agente com a nota do Heitor nas vagas do benchmark.

Lê benchmark/vagas.json e benchmark/minhas_notas.csv, calcula a nota do agente com a mesma calcular_nota do radar e o
perfil.json, e mostra:
- diferença média: quantos pontos, em média, a nota do agente fica longe da minha;
- perto: em quantas vagas a diferença é menor que PERTO pontos;
- mesma faixa: em quantas as duas notas caem na mesma faixa (80+, 50-79, abaixo de 50);
- mesma ordem: entre dois pares de vagas, em quantos % o agente prefere a mesma que eu;
- a tabela das vagas, da maior discordância para a menor.
Com mais de uma rodada, as métricas saem também por rodada: as regras foram ajustadas olhando a rodada 1, então as
rodadas seguintes mostram se o ajuste vale para vagas que ele não viu. Vagas ainda sem nota ficam de fora.

Não usa internet nem modelo. Uso (da raiz do projeto): python -m benchmark.comparar
"""
import csv
import json
from itertools import combinations
from pathlib import Path

from radar_estagio.nota import calcular_nota
from radar_estagio.tools import _detectar_area, carregar_perfil

PASTA = Path(__file__).parent
PERTO = 15  # diferença (em pontos) que ainda conta como "perto"


def faixa(nota: int) -> str:
    if nota >= 80:
        return "80+"
    if nota >= 50:
        return "50-79"
    return "<50"


def carregar_minhas_notas() -> dict[int, dict]:
    """{numero: {"nota": int, "observacao": str}}. A coluna observacao é opcional; linhas sem nota ficam de fora."""
    with open(PASTA / "minhas_notas.csv", encoding="utf-8-sig", newline="") as f:
        return {
            int(linha["numero"]): {"nota": int(linha["minha_nota"]), "observacao": (linha.get("observacao") or "").strip()}
            for linha in csv.DictReader(f, delimiter=";")
            if linha["minha_nota"].strip()
        }


def mesma_ordem(linhas: list[dict]) -> float:
    """% dos pares de vagas em que o agente prefere a mesma vaga que eu.
    Pares em que dei a mesma nota às duas ficam de fora (não tenho preferência); empate do agente conta meio acerto."""
    acertos, pares = 0.0, 0
    for a, b in combinations(linhas, 2):
        minha = a["minha"] - b["minha"]
        if minha == 0:
            continue
        agente = a["agente"] - b["agente"]
        pares += 1
        if agente == 0:
            acertos += 0.5
        elif (minha > 0) == (agente > 0):
            acertos += 1
    return 100 * acertos / pares


def mostrar_metricas(nome: str, linhas: list[dict]) -> None:
    total = len(linhas)
    media = sum(l["diferenca"] for l in linhas) / total
    perto = sum(l["diferenca"] < PERTO for l in linhas)
    mesma_faixa = sum(faixa(l["minha"]) == faixa(l["agente"]) for l in linhas)
    print(f"{nome}: {total} vagas")
    print(f"  Diferença média: {media:.1f} pontos")
    print(f"  Perto (diferença < {PERTO}): {perto} de {total}")
    print(f"  Mesma faixa: {mesma_faixa} de {total}")
    print(f"  Mesma ordem: {mesma_ordem(linhas):.0f}% dos pares")


def main() -> None:
    with open(PASTA / "vagas.json", encoding="utf-8") as f:
        vagas = json.load(f)
    perfil = carregar_perfil()["perfil"]
    minhas = carregar_minhas_notas()

    linhas = []
    sem_nota = [v["numero"] for v in vagas if v["numero"] not in minhas]
    for vaga in vagas:
        if vaga["numero"] not in minhas:
            continue
        minha = minhas[vaga["numero"]]
        vaga["area"] = _detectar_area(vaga["titulo"])  # recalcula: o vagas.json guarda a área da época em que foi montado
        agente = calcular_nota(vaga, perfil)["nota"]
        linhas.append({"numero": vaga["numero"], "rodada": vaga.get("rodada", 1), "titulo": vaga["titulo"], "minha": minha["nota"], "agente": agente,
                       "diferenca": abs(agente - minha["nota"]), "observacao": minha["observacao"]})

    if sem_nota:
        print(f"Sem nota ainda (fora da conta): {len(sem_nota)} vagas, da {sem_nota[0]} à {sem_nota[-1]}")
    mostrar_metricas("Todas", linhas)
    rodadas = sorted({l["rodada"] for l in linhas})
    if len(rodadas) > 1:
        for rodada in rodadas:
            mostrar_metricas(f"Rodada {rodada}", [l for l in linhas if l["rodada"] == rodada])
    print()
    print(f"{'nº':>3}  {'rod':>3}  {'minha':>5}  {'agente':>6}  {'dif':>4}  título")
    for l in sorted(linhas, key=lambda l: -l["diferenca"]):
        sinal = "+" if l["agente"] > l["minha"] else "-" if l["agente"] < l["minha"] else " "
        obs = f"  ({l['observacao']})" if l["observacao"] else ""
        print(f"{l['numero']:>3}  {l['rodada']:>3}  {l['minha']:>5}  {l['agente']:>6}  {sinal}{l['diferenca']:>3}  {l['titulo'][:55]}{obs}")


if __name__ == "__main__":
    main()
