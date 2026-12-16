"""Monta a lista de vagas do benchmark a partir das respostas da SerpApi salvas em dados_serpapi/ (fora do Git).

A fonte do benchmark é o benchmark/vagas.json, que vai para o repo: assim o resultado pode ser conferido por quem não tem
os JSONs, e não muda quando o código de busca mudar. Rodar de novo só ACRESCENTA vagas: as que já estão na lista
mantêm o número e a nota, e as novas entram no fim, marcadas com o número da rodada.

Gera ou atualiza três arquivos em benchmark/:
- vagas.json: as vagas que passam no filtro, já convertidas, com um número e a rodada;
- para_avaliar.md: as vagas para ler, SEM a nota do agente, separadas por rodada;
- minhas_notas.csv: uma linha por vaga; as novas entram com a coluna minha_nota em branco, para preencher.

Uso (da raiz do projeto):
    python -m benchmark.montar_lista                   # todos os JSONs de dados_serpapi/
    python -m benchmark.montar_lista "*_16dez.json"    # só os JSONs de uma rodada de buscas
"""
import csv
import glob
import json
import sys
from pathlib import Path

from radar_estagio.filtro import passa_no_filtro
from radar_estagio.tools import _converter_vaga_serpapi

PASTA = Path(__file__).parent
PASTA_SERPAPI = PASTA.parent / "dados_serpapi"


def carregar_vagas(padrao: str) -> list[dict]:
    """As vagas dos JSONs que batem com o padrão, convertidas, sem repetir (mesmo título e empresa) e que passam no filtro."""
    vistas = {}
    for arquivo in sorted(glob.glob(str(PASTA_SERPAPI / padrao))):
        with open(arquivo, encoding="utf-8") as f:
            resposta = json.load(f)
        for bruta in resposta.get("jobs_results", []):
            vaga = _converter_vaga_serpapi(bruta)
            vistas.setdefault((vaga["titulo"], vaga["empresa"]), vaga)
    return [v for v in vistas.values() if passa_no_filtro(v)]


def escrever_para_avaliar(vagas: list[dict]) -> None:
    linhas = [
        "# Vagas para avaliar",
        "",
        "Para cada vaga, dê uma nota de 0 a 100 em `minhas_notas.csv`: **o quanto ela combina com você hoje**",
        "(o que ela pede e você já sabe, e o quanto é da área que você quer). Não é a chance de ser chamado.",
        "Pense em faixas: 80+ eu me candidataria já; 50-79 talvez; abaixo de 50 não combina.",
        "",
    ]
    rodada_atual = None
    for vaga in vagas:
        if vaga["rodada"] != rodada_atual:
            rodada_atual = vaga["rodada"]
            linhas += [f"# Rodada {rodada_atual}", ""]
        local = " · ".join(p for p in (vaga["cidade"], vaga["modalidade"]) if p) or "local não informado"
        linhas += [
            "---",
            "",
            f"## {vaga['numero']}. {vaga['titulo']}",
            "",
            f"**Empresa:** {vaga['empresa'] or 'não informada'} · **Local:** {local}",
            "",
            vaga["descricao"].strip(),
            "",
        ]
    (PASTA / "para_avaliar.md").write_text("\n".join(linhas), encoding="utf-8")


def atualizar_planilha(vagas: list[dict]) -> None:
    """Acrescenta uma linha em branco para cada vaga que ainda não está na planilha. As notas já dadas ficam como estão."""
    caminho = PASTA / "minhas_notas.csv"
    linhas = []
    if caminho.exists():
        with open(caminho, encoding="utf-8-sig", newline="") as f:
            linhas = list(csv.DictReader(f, delimiter=";"))
    colunas = list(linhas[0].keys()) if linhas else ["numero", "titulo", "minha_nota"]
    ja_tem = {int(linha["numero"]) for linha in linhas}
    for vaga in vagas:
        if vaga["numero"] not in ja_tem:
            linhas.append({coluna: "" for coluna in colunas} | {"numero": vaga["numero"], "titulo": vaga["titulo"]})
    # utf-8-sig e ";" para o Excel em português abrir com acento e em colunas certas
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        planilha = csv.DictWriter(f, fieldnames=colunas, delimiter=";")
        planilha.writeheader()
        planilha.writerows(linhas)


def main() -> None:
    padrao = sys.argv[1] if len(sys.argv) > 1 else "*.json"
    caminho = PASTA / "vagas.json"
    lista = []
    if caminho.exists():
        with open(caminho, encoding="utf-8") as f:
            lista = json.load(f)
    for vaga in lista:
        vaga.setdefault("rodada", 1)  # a primeira lista foi montada antes de existir rodada

    na_lista = {(v["titulo"], v["empresa"]) for v in lista}
    novas = [v for v in carregar_vagas(padrao) if (v["titulo"], v["empresa"]) not in na_lista]
    rodada = max((v["rodada"] for v in lista), default=0) + 1
    proximo = max((v["numero"] for v in lista), default=0) + 1
    for numero, vaga in enumerate(novas, start=proximo):
        vaga["numero"] = numero
        vaga["rodada"] = rodada
    lista += novas

    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(lista, f, ensure_ascii=False, indent=2)
    escrever_para_avaliar(lista)
    atualizar_planilha(lista)
    print(f"{len(novas)} vagas novas (rodada {rodada}); {len(lista)} no total em benchmark/.")


if __name__ == "__main__":
    main()
