"""Monta a lista de vagas do benchmark a partir das respostas da SerpApi salvas em dados_serpapi/ (fora do Git).

Roda uma vez só. Depois disso a fonte do benchmark é o benchmark/vagas.json, que vai para o repo: assim o resultado pode
ser conferido por quem não tem os JSONs, e não muda quando o código de busca mudar.

Gera três arquivos em benchmark/:
- vagas.json: as vagas que passam no filtro, já convertidas, com um número cada;
- para_avaliar.md: as mesmas vagas para ler, SEM a nota do agente;
- minhas_notas.csv: uma linha por vaga com a coluna minha_nota em branco, para preencher.

Uso (da raiz do projeto): python -m benchmark.montar_lista
"""
import csv
import glob
import json
from pathlib import Path

from radar_estagio.filtro import passa_no_filtro
from radar_estagio.tools import _converter_vaga_serpapi

PASTA = Path(__file__).parent
PASTA_SERPAPI = PASTA.parent / "dados_serpapi"


def carregar_vagas() -> list[dict]:
    """Todas as vagas dos JSONs, convertidas, sem repetir (mesmo título e empresa) e que passam no filtro."""
    vistas = {}
    for arquivo in sorted(glob.glob(str(PASTA_SERPAPI / "*.json"))):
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
    for vaga in vagas:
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


def escrever_planilha(vagas: list[dict]) -> None:
    caminho = PASTA / "minhas_notas.csv"
    if caminho.exists():  # não apagar notas já preenchidas
        print(f"{caminho.name} já existe: não foi sobrescrito.")
        return
    # utf-8-sig e ";" para o Excel em português abrir com acento e em colunas certas
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        planilha = csv.writer(f, delimiter=";")
        planilha.writerow(["numero", "titulo", "minha_nota"])
        for vaga in vagas:
            planilha.writerow([vaga["numero"], vaga["titulo"], ""])


def main() -> None:
    vagas = carregar_vagas()
    for numero, vaga in enumerate(vagas, start=1):
        vaga["numero"] = numero
    with open(PASTA / "vagas.json", "w", encoding="utf-8") as f:
        json.dump(vagas, f, ensure_ascii=False, indent=2)
    escrever_para_avaliar(vagas)
    escrever_planilha(vagas)
    print(f"{len(vagas)} vagas salvas em benchmark/.")


if __name__ == "__main__":
    main()
