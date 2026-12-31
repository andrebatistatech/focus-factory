# focus-factory

**O mercado acerta as previsões de inflação, Selic e câmbio?**

Este projeto compara as expectativas do [Relatório Focus](https://www.bcb.gov.br/publicacoes/focus),
do Banco Central do Brasil, com o que de fato aconteceu. Ele é construído em partes pequenas,
e cada parte tem uma nota de estudo que explica as decisões.

## Como rodar

Só precisa de [Docker](https://docs.docker.com/get-docker/).

```bash
git clone https://github.com/andrebatistatech/focus-factory.git
cd focus-factory
docker compose up --build      # roda a aplicação
docker compose run --rm --build test   # roda os testes
```

`docker compose up` baixa os dados brutos do Banco Central (66 consultas, cerca de 5 MB) para um
volume do Docker, monta as tabelas limpas, confere a qualidade delas e gera o relatório. Rodar de novo não baixa o
que já está guardado. Para ver o resultado:

```bash
docker compose run --rm app cat data/clean/forecasts.csv   # 165 previsões
docker compose run --rm app cat data/clean/actuals.csv     # 55 valores realizados
```

Para baixar tudo outra vez:

```bash
docker compose run --rm app python -m focus_factory run --refresh
```

## Resultado

[**Relatório completo**](docs/resultado.md). Resumo do erro absoluto médio, com o palpite ingênuo
("fica como está") entre parênteses:

| Indicador | Anos | Começo do ano | Julho | Dezembro |
|---|---|---|---|---|
| IPCA (pontos) | 25 | 1,62 (2,14) | 1,23 (1,77) | 0,29 (0,85) |
| Meta Selic (pontos) | 25 (19 em dezembro) | 2,50 (3,03) | 1,30 (1,86) | 0,17 (0,50) |
| Câmbio (R$) | 5 | 0,61 (0,62) | 0,39 (0,25) | 0,14 (0,06) |

O erro cai ao longo do ano nos três. No IPCA e na Selic o Focus erra menos que o palpite ingênuo;
no câmbio, empata no começo do ano e perde em julho e dezembro, mas são só 5 anos.

```bash
docker compose run --rm app cat data/gold/relatorio.md   # o relatório
docker compose run --rm app cat data/gold/acertos.csv    # a tabela, linha a linha
```

## Gate

Antes de entrar na `main`, cada versão passa por três checagens: specs aprovadas, lint e testes
([spec 002](docs/spec/002-gates.md)). O GitHub Actions roda o gate em cada Pull Request e publica
um **recibo** que vale somente para aquele commit. Para rodar na sua máquina:

```bash
bash scripts/gate.sh       # escreve recibo/recibo.md
bash scripts/test_gate.sh  # testa o próprio gate
```

## Fábrica de agentes

Três agentes (testa, implementa, revisa) fazem uma tarefa pequena, coordenados por um script sem
IA ([spec 003](docs/spec/003-fabrica.md)). Nenhum tem terminal, roda teste ou faz push. Para rodar
é preciso um token do Claude ([como fazer](docs/estudo/07-fabrica.md)).

```bash
bash scripts/factory.sh factory/tasks/<tarefa>.md
bash scripts/test_factory.sh   # testa a fábrica com um claude de mentira, sem custo
```

## Observador

Uma página com o que cada agente fez, em quanto tempo, a que custo, e o custo por entrega aceita
([spec 004](docs/spec/004-observer.md)). A fábrica a gera em `factory/runs/index.html`; para
gerar de novo:

```bash
bash scripts/observer.sh
```

## Roteiro

| # | Parte | Situação |
|---|---|---|
| 1 | Repositório e Docker ([nota](docs/estudo/01-repositorio-e-docker.md)) | pronta |
| 2 | [Spec](docs/spec/001-acerto-do-focus.md): o que construir e como saber que está pronto ([nota](docs/estudo/02-spec.md)) | pronta |
| 3 | Ingestão do dado bruto ([nota](docs/estudo/03-ingestao.md)) | pronta |
| 4 | Limpeza e testes de qualidade ([nota](docs/estudo/04-limpeza.md)) | pronta |
| 5 | Modelo analítico que responde à pergunta ([nota](docs/estudo/05-modelo.md)) | pronta |
| 6 | Gates: nada entra sem passar nas checagens ([nota](docs/estudo/06-gates.md)) | pronta |
| 7 | Fábrica de agentes: testa, implementa, revisa ([nota](docs/estudo/07-fabrica.md)) | pronta |
| 8 | Observador: o que cada agente fez, em quanto tempo e a que custo ([nota](docs/estudo/08-observer.md)) | pronta |
