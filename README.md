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

Hoje a aplicação apenas informa a própria versão: a parte 1 entrega a base, sem dados ainda.

## Roteiro

| # | Parte | Situação |
|---|---|---|
| 1 | Repositório e Docker ([nota](docs/estudo/01-repositorio-e-docker.md)) | pronta |
| 2 | [Spec](docs/spec/001-acerto-do-focus.md): o que construir e como saber que está pronto ([nota](docs/estudo/02-spec.md)) | pronta |
| 3 | Ingestão do dado bruto | próxima |
| 4 | Limpeza e testes de qualidade | |
| 5 | Modelo analítico que responde à pergunta | |
| 6 | Gates: nada entra sem passar nas checagens | |
| 7 | Fábrica de agentes (planejar, implementar, revisar) | |
| 8 | Observador: o que cada agente fez, em quanto tempo e a que custo | |
