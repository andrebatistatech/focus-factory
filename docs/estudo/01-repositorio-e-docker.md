# Parte 1: repositório e Docker

## Qual problema isso resolve?

"Na minha máquina funciona." Quem avalia um portfólio precisa rodar o projeto sem instalar
Python nem adivinhar versões. Com Docker, o ambiente vai junto com o código.

## Imagem e contêiner

- **Imagem:** pacote pronto com sistema, Python, bibliotecas e código. É a receita já cozida.
- **Contêiner:** uma execução dessa imagem. Pode ser apagado e recriado sem perder nada do projeto.

## Cada arquivo, e por quê

| Arquivo | Para que serve |
|---|---|
| `Dockerfile` | Receita da imagem |
| `compose.yaml` | Dá nome aos serviços (`app`, `test`) para rodar com um comando |
| `.dockerignore` | Define o que o Docker pode ler; segredo e lixo ficam fora da imagem |
| `.gitignore` | Define o que nunca vai para o GitHub (`.env`, dados baixados) |
| `.gitattributes` | Força fim de linha LF: o CRLF do Windows quebra scripts no Linux do contêiner |
| `pyproject.toml` | Nome, versão e dependências do projeto |
| `uv.lock` | Versão exata e hash de cada dependência |
| `src/focus_factory/` | O código. A pasta `src` faz o teste usar o pacote instalado |
| `tests/` | Prova de que instala e roda |

## Decisões do Dockerfile

1. **Versões fixadas.** A imagem do Python é presa por `sha256`, não só por nome. O nome
   `3.12-slim-bookworm` muda de conteúdo com o tempo; o `sha256` não. O preço: atualizar
   passa a ser uma ação nossa, inclusive para correções de segurança.
2. **Dependências antes do código.** O Docker guarda cada passo em cache. Mudou só o código,
   as dependências não são baixadas de novo.
3. **Dois alvos, `test` e `app`.** A imagem da aplicação não leva ferramenta de teste.
4. **Usuário sem privilégio.** O processo não roda como `root`; um erro tem menos alcance.

## Ligação com a palestra

No material do The Plumbers (10/12/2026), o *harness* é o ambiente em que o agente trabalha, e
o *gate* é a checagem que libera ou barra uma mudança. `docker compose run --rm test` é o
primeiro gate: quando os agentes chegarem, eles serão julgados pelo mesmo comando.

## Teste você mesmo

1. Mude o texto em `__main__.py` e rode `docker compose up --build`. Quais passos vieram do cache?
2. Quebre de propósito o teste em `tests/test_smoke.py`. O que o comando devolve?
3. Explique, sem olhar, por que `uv.lock` vai para o git e `.env` não.
