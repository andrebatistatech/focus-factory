# Parte 2: a spec

## Por que escrever antes de programar?

Um agente faz o que foi pedido, não o que você quis dizer. "Veja se o mercado acerta" permite
dezenas de interpretações. A spec escolhe uma e escreve como conferir.

Na palestra do The Plumbers (10/12/2026), o fluxo da fábrica é: pedido, spec, **gate humano 1**,
plano, implementação, verificação, evidência, **gate humano 2**. Aqui o gate 1 é a sua aprovação
do Pull Request que traz a spec.

## Como esta spec foi montada

1. **Pergunta primeiro**, depois as fontes que ela exige. Nada de baixar tudo porque dá.
2. **Olhar o dado real antes de definir regra.** As duas linhas por data e as datas futuras só
   apareceram consultando a API.
3. **Critério de aceite com número.** "Funciona bem" não é testável; CA-06 (diferença de até
   0,01 ponto) é.
4. **Gabarito antes do código.** Se o gabarito sai do próprio programa, o teste só confirma o
   que o programa já faz.

## Três ideias para levar

- **Viés de antecipação:** usar na previsão um dado que ainda não existia naquele dia. Faz
  qualquer método parecer ótimo. Por isso CA-05 e CA-09.
- **Linha de base:** dizer que o erro foi de 0,9 ponto não informa nada sozinho. Contra o palpite
  "fica como está", informa.
- **Ausente não é zero:** um zero entra na média e mente; o ausente avisa.

## O que o gabarito já sugere

Em janeiro, o IPCA ficou fora da tolerância de 0,5 ponto nos 5 anos de 2021 a 2025; a um mês do
fim, ficou dentro nos 5. São poucos anos: é uma pista, não uma conclusão.

## Perguntas para você responder antes de aprovar

1. Por que usar a mediana, e não a média?
2. Se a tolerância do IPCA fosse 1 ponto, quantos acertos em `12m` haveria de 2021 a 2025?
3. Por que o gabarito não prova que a ingestão está certa?
