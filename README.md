<p align="center">
  <img src="docs/banner.svg" alt="Radar de Estágio: agente de IA que encontra e avalia vagas de estágio em TI" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3">
  <img src="https://img.shields.io/badge/Google%20ADK-agente-4285F4?style=for-the-badge&logo=google&logoColor=white" alt="Google ADK">
  <img src="https://img.shields.io/badge/Gemini-modelo-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini">
  <img src="https://img.shields.io/badge/FastAPI-API-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/MCP-servidor-111827?style=for-the-badge" alt="Servidor MCP">
  <img src="https://img.shields.io/badge/testes-63%20pytest-22c55e?style=for-the-badge&logo=pytest&logoColor=white" alt="63 testes com pytest">
</p>

## 📡 O que é

Agente de IA que procura vagas de **estágio em TI** (Goiânia e remoto), descarta as que não servem para um estudante e
compara cada vaga que sobra com o meu currículo: dá uma nota de compatibilidade, mostra o que eu já tenho, o que estou
estudando e o que falta.

A parte que precisa ser confiável (filtro, nota, banco) é **regra em código**, e foi medida contra as minhas próprias notas
em 36 vagas reais. O **LLM** (Gemini) fica com o que regra não faz bem: entender o pedido, escolher a ferramenta, ler um
print de vaga e escrever a resposta.

## 🎯 Por que existe

Procurar estágio em sites de vaga dá muito trabalho manual: metade dos anúncios marcados como "estágio" pede anos de
experiência, é de outra área ou é de outra cidade. Este projeto faz esse filtro por mim e ajuda a decidir em quais vagas
vale a pena me candidatar primeiro.

## ⚙️ Como funciona

```mermaid
flowchart TD
    T(["🖥️ Tela de chat<br/>localhost:8000"]) -->|mensagem| A["🤖 Agente<br/>Gemini + Google ADK"]
    T -->|GET /vagas · POST /vagas/analisar| API["⚡ API FastAPI<br/>só regra, sem LLM"]
    A -->|ferramentas via MCP| M["🔌 Servidor MCP"]
    M --> S["🔎 Google Jobs<br/>via SerpApi"]
    S --> F{"🚦 Filtro de regras"}
    F -->|não serve| X["❌ Descartada"]
    F -->|passa| C["🧮 Nota em código"]
    P["📄 perfil.json<br/>tirado do currículo"] --> C
    C --> B[("🗄️ SQLite<br/>vagas salvas")]
    API --> B
    API --> C
```

Um servidor só (`uvicorn radar_estagio.api:app`) entrega a tela, o agente e a API. O chat passa pelo agente; o que é só
regra (ver as vagas salvas, dar nota a uma vaga colada) a tela pede direto à API, na hora e sem gastar o Gemini.

1. **Busca:** o agente transforma o pedido em termos curtos (por exemplo, "dados", "backend") e faz uma busca em Goiânia
   por termo, mais uma remota. Sem tema, faz 5 buscas: "TI", "dados" e "programação" em Goiânia, e "dados" e
   "desenvolvedor" remoto (escolhidas medindo quantas vagas cada termo traz e quantas passam no filtro).
2. **Limpeza:** a mesma vaga aparece em vários sites, então as repetidas saem (mesmo título e empresa).
3. **Filtro (só barra com certeza):** uma vaga sai quando
   - não é de TI (nem no título nem na descrição);
   - não é estágio;
   - pede anos de experiência, ou é pleno/sênior;
   - é presencial fora de Goiânia/Aparecida;
   - é de programação e não usa nenhuma das linguagens que eu sei.

   Na dúvida (informação faltando), a vaga fica.
4. **Nota de 0 a 100 (código, sem modelo):** a mesma vaga sempre recebe a mesma nota.
   - **70 pontos de tecnologias:** quanto do que a vaga pede o perfil cobre. Python vale 3; FastAPI, LLMs e SQL valem 2;
     as demais, 1. O que está em estudo vale metade. Vaga sem nenhuma tecnologia reconhecida fica no meio (não é boa
     nem ruim: é falta de informação).
   - **30 pontos de área:** dados e IA valem o máximo; backend, um pouco menos; suporte, infraestrutura e redes ficam
     fora do objetivo (nota no máximo 50).
   - **Corte (nota 0):** exigência que eu não cumpro, como período maior que o meu, graduação concluída ou formatura até
     uma data antes da minha. Se não posso me candidatar, a vaga não vale nada.
   - A resposta mostra **Você já tem**, **Em estudo**, **Lacunas** e **Atenção** (cortes e cidade fora de Goiânia).
5. **Banco:** as vagas que passam no filtro ficam salvas em SQLite e voltam marcadas como **nova** ou **já vista**. A nota
   não é guardada: é recalculada a cada consulta, com as regras e o perfil atuais.

### 🧠 O que é regra e o que é LLM

| Parte | Quem faz | Por quê |
|---|---|---|
| Filtro, nota, banco, API | **Regra em código** | Precisa dar sempre o mesmo resultado, ser de graça e poder ser testada |
| Entender o pedido e montar os termos de busca | LLM | Linguagem natural ("tem algo de dados remoto?") |
| Escolher a ferramenta e escrever a resposta | LLM | É o papel do agente |
| Ler uma vaga a partir de um print | LLM (Gemini lê imagem) | Regra não lê imagem |
| Achar no currículo os trechos parecidos com a vaga | Embeddings (RAG) | Busca por significado; é só evidência e não muda a nota |

O [benchmark](#-benchmark-a-nota-bate-com-a-minha) mostra por que a nota ficou em código, e também onde ela erra.

## 📏 Benchmark: a nota bate com a minha?

Dei nota de 0 a 100 a **36 vagas reais** (só as que passam no filtro), sem ver a nota do agente, e comparei.

**Rodada 1 (23 vagas):** ajustei as regras uma de cada vez, medindo a cada passo.

| Passo | Diferença média | Perto (< 15 pontos) | Mesma faixa | Mesma ordem |
|---|---|---|---|---|
| Linha de base | 23,1 | 8 de 23 | 7 de 23 | 57% |
| Corte (nota 0) e formatura | 16,4 | 11 | 9 | 74% |
| Dados e IA no máximo de área | 15,5 | – | – | – |
| Perfil com o currículo novo | 14,8 | 12 | 10 | 77% |
| Sem requisitos no meio; visão computacional é IA; redes e infraestrutura fora | **9,7** | **15** | **18** | **82%** |

**Rodada 2 (13 vagas novas, de dados e IA):** medi **sem mexer nas regras**, para ver se o ajuste vale para vagas que ele
não viu. E comparei com uma nota dada pelo Gemini, com o mesmo critério e o mesmo perfil ([`nota_gemini.py`](benchmark/nota_gemini.py)).

| | Regra | Gemini |
|---|---|---|
| Rodada 1: diferença média / mesma ordem | **9,7** / **82%** | 24,8 / 79% |
| Rodada 2: diferença média / mesma ordem | **16,6** / 52% | 17,8 / **71%** |
| Todas (36): diferença média / mesma ordem | **12,2** / 76% | 22,3 / **83%** |

O que isso mostra:

- **Parte do acerto da rodada 1 era sobreajuste:** nas vagas novas a diferença subiu de 9,7 para 16,6.
- **A regra acerta a escala; o Gemini acerta a ordem.** O Gemini leu o que palavra-chave não lê: vaga em Anápolis
  (a SerpApi dizia Goiânia), anúncio em alemão, visitas em Belo Horizonte, "último ano da graduação". Mas foi radical:
  deu 0 a vagas de suporte em que eu dei 50.
- **O que sobra para a regra é leitura de texto:** idioma, "desejável" (conta como lacuna), cidade escrita só na
  descrição, tipo de trabalho com dados (BI, RH, engenharia).

Por isso a nota continua em código, e o próximo passo natural é um híbrido: a regra dá o número e o LLM só lê o texto para
marcar cortes e avisos. As notas, as vagas e as respostas do Gemini estão em [`benchmark/`](benchmark/).

## 🖥️ Tela e API

A tela ([`tela/index.html`](tela/index.html)) é HTML, CSS e JavaScript puros, sem framework:

- conversa com o agente, com as respostas formatadas;
- **conversas antigas na lateral:** o ADK guarda cada conversa (`radar_estagio/.adk/`), e clicar reabre e continua de
  onde parou;
- **Vagas salvas** lê a API direto: aparece na hora, sem passar pelo agente.

A API ([`radar_estagio/api.py`](radar_estagio/api.py)) é montada no mesmo app do ADK (`get_fast_api_app`) e chama as
mesmas funções que o agente usa pelo MCP, sem regra duplicada:

| Rota | O que faz | Custo |
|---|---|---|
| `GET /vagas?area=&modalidade=&limite=` | Vagas salvas, com a nota | nenhum |
| `POST /vagas/analisar` | Nota de uma vaga colada (título e descrição) | nenhum; `?evidencias=true` traz os trechos do currículo (1 chamada de embedding) |
| `GET /saude` | Diz se o servidor está de pé | nenhum |
| `/run`, sessões | O chat (rotas do ADK) | Gemini e, nas buscas, SerpApi |

Entradas inválidas (título vazio, área que não existe, limite fora de 1 a 100) devolvem **422**; falha no banco ou no
perfil, **503**. A documentação interativa fica em `http://localhost:8000/docs`.

```bash
curl -X POST http://localhost:8000/vagas/analisar -H "Content-Type: application/json" \
     -d '{"titulo": "Estágio em Ciência de Dados", "descricao": "Requisitos: Python, SQL, pandas e Power BI."}'
```

```json
{"compatibilidade": {"nota": 90, "voce_ja_tem": ["Python", "sql", "pandas"], "em_estudo": [],
 "lacunas": ["power bi"], "atencao": [], "sem_requisitos_claros": false}, "evidencias": null}
```

### Servidor MCP

As ferramentas (`buscar_vagas`, `listar_vagas_salvas`, `analisar_vaga` e `carregar_perfil`) ficam em um **servidor MCP**
([`mcp_server.py`](radar_estagio/mcp_server.py)). O agente liga o servidor como um processo à parte e descobre as
ferramentas por ele. Com isso, qualquer cliente MCP (o Claude Desktop, por exemplo) pode usar o radar.

> [!NOTE]
> O agente **nunca se candidata nem envia nada** em nome do usuário: ele só busca e organiza.

## 🛠️ Tecnologias

| Parte | Tecnologia |
|---|---|
| Agente | [Google ADK](https://google.github.io/adk-docs/) com Gemini |
| Ferramentas | Servidor [MCP](https://modelcontextprotocol.io/) |
| API e servidor | [FastAPI](https://fastapi.tiangolo.com/) e Uvicorn |
| Fonte de vagas | Google Jobs via [SerpApi](https://serpapi.com/) |
| Banco de dados | SQLite com [SQLAlchemy](https://www.sqlalchemy.org/) |
| Busca no currículo (RAG) | Embeddings do Gemini e [ChromaDB](https://www.trychroma.com/) |
| Tela | HTML, CSS e JavaScript puros |
| Testes | pytest (63 testes, sem gastar API) |

## 🚀 Como rodar

Pré-requisitos: Python 3, uma chave da [API do Gemini](https://aistudio.google.com/apikey) e uma chave da
[SerpApi](https://serpapi.com/) (o plano grátis dá 250 buscas por mês).

```bash
git clone https://github.com/heitorcavss/radar-de-estagio.git
cd radar-de-estagio
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/macOS
pip install -r requirements.txt
cp radar_estagio/.env.example radar_estagio/.env   # e preencha as chaves
```

Suba o servidor e abra `http://localhost:8000`:

```bash
uvicorn radar_estagio.api:app
```

Para usar com o seu currículo, edite `radar_estagio/perfil.json`. A interface padrão do ADK (`adk web`) também funciona.

> Sem tema, uma pergunta sobre vagas gasta 5 buscas da SerpApi (com tema, 4). Ver as vagas salvas e dar nota a uma vaga
> colada não gastam nada. O banco (`radar_estagio/radar_estagio.db`) é criado na primeira busca e fica fora do Git.

### Testes e benchmark

```bash
pytest                              # 63 testes: filtro, nota e API (banco em memória, sem chamar API nenhuma)
python -m benchmark.comparar        # regra x minhas notas x Gemini nas 36 vagas (lê os arquivos, sem chamar API)
python -m benchmark.nota_gemini     # pede ao Gemini a nota das vagas que ainda não têm (1 chamada por vaga)
```

## 📁 Estrutura

```
radar_estagio/
├── agent.py         # o agente: instruções e ferramentas (via MCP)
├── api.py           # servidor único: tela, rotas do agente e a API em regra
├── tools.py         # buscar_vagas, listar_vagas_salvas, analisar_vaga, carregar_perfil e os detectores
├── filtro.py        # regras que descartam vagas
├── nota.py          # nota de compatibilidade, por palavras-chave
├── banco.py         # banco SQLite: salvar e consultar vagas
├── curriculo_rag.py # busca no currículo por significado (embeddings do Gemini + ChromaDB)
├── mcp_server.py    # servidor MCP: oferece as ferramentas a qualquer cliente MCP
├── perfil.json      # perfil tirado do currículo
└── .env.example     # modelo das chaves de API
tela/index.html      # tela de chat
tests/               # testes do filtro, da nota e da API
benchmark/           # vagas, minhas notas, notas do Gemini e os scripts que comparam
NOTAS.md             # diário de decisões, bugs encontrados e o que aprendi
```

## ⚠️ Limitações conhecidas

- A nota só enxerga as tecnologias da lista do [`nota.py`](radar_estagio/nota.py) e não lê "desejável": tudo o que a
  vaga cita conta como requisito.
- Cidade escrita só no meio da descrição não é lida; o local vem da SerpApi.
- Idioma do anúncio não é verificado (uma vaga em alemão passou no filtro).
- Em Goiânia quase não há estágio de IA: a busca "estágio inteligência artificial Goiânia" trouxe 1 vaga.
- A área da vaga é gravada no banco quando ela é salva; uma melhoria no detector não muda as vagas antigas.
- O benchmark tem uma pessoa só avaliando, e 36 vagas.

## 📓 Decisões e aprendizados

O [NOTAS.md](NOTAS.md) registra o caminho do projeto: por que troquei de fonte de vagas (Adzuna e Gupy foram testados e
descartados), os bugs que o filtro teve com vagas reais, o RAG no currículo, o servidor MCP e o que aprendi de Python e Git
no processo.

## 🗺️ Roadmap

- [x] Agente com busca de vagas reais (Google Jobs via SerpApi)
- [x] Filtro de regras (TI, estágio, experiência, cidade, linguagem)
- [x] Nota de compatibilidade calculada em código
- [x] Banco de dados com vagas novas e já vistas
- [x] Busca por significado no currículo (RAG)
- [x] Servidor MCP
- [x] Avaliar uma vaga por print
- [x] Testes automatizados com pytest
- [x] Benchmark: nota da regra x minhas notas x nota do Gemini
- [x] API em FastAPI e servidor único com a tela
- [x] Conversas antigas na tela
- [ ] Híbrido: o LLM lê o texto da vaga para marcar cortes e avisos que a regra não vê
- [ ] Busca no currículo por requisito da vaga, e não pela descrição inteira
- [ ] Busca por significado nas vagas salvas

## 👤 Autor

**Heitor Cabral**, estudante de Engenharia de Software no IFG.
