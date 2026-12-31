# Parte 9: planejador de ingestão (etapa 1, o perfil)

A [spec 005](../spec/005-planejador.md) divide o trabalho em etapas. A primeira não usa IA:

```bash
bash scripts/profile.sh <nome> <url>
```

Ela grava `planos/<nome>/perfil.json` (as medidas) e `tests/fixtures/fontes/<nome>/amostra.json`
(um pedaço do dado, para os testes). Leia a amostra antes do commit: o repositório é público.

## Por que medir sem IA

Contar vazios e valores distintos é cálculo: um script faz sem custo e sempre igual. O agente
planejador vai receber essas medidas em vez do dado inteiro.

## Por que tanta trava para ler uma URL

A resposta vem de um desconhecido e o endereço pode redirecionar. O script só alcança endereços
públicos, confere o endereço no momento de conectar (inclusive após redirecionamento) e limita
tamanho e tempo, mesmo quando a resposta vem comprimida.

## O que o dado real ensinou

A primeira execução, na lista de municípios do IBGE, mostrou dois defeitos que os testes com
exemplos inventados não pegaram. Um município vem com `microrregiao: null`, e o perfil criava um
campo fantasma. E a amostra, com os primeiros registros, deixava esse município de fora: o código
gerado depois nunca seria testado contra o caso que o quebra. Os dois têm teste agora.

## Perguntas

1. Por que a amostra não pode ser só os primeiros registros?
2. Por que conferir o endereço na hora de conectar, e não antes?
