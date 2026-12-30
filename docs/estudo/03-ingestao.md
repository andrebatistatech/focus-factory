# Parte 3: ingestão do dado bruto

## A ideia

Guardar a resposta da API **exatamente como veio**, antes de qualquer limpeza. Se uma regra de
limpeza estiver errada, dá para refazer tudo sem baixar de novo, e sem depender de a API ainda
responder a mesma coisa. Na engenharia de dados, essa camada se chama *bronze*.

Cada consulta vira dois arquivos:

- `nome.json`: os bytes recebidos;
- `nome.meta.json`: de qual URL, quando, tamanho e `sha256` (a impressão digital do conteúdo).

## Três propriedades, e onde estão no código

| Propriedade | O que significa | Como (`ingest.py`) |
|---|---|---|
| Idempotência (CA-02) | Rodar de novo não duplica nem baixa à toa | `is_stored` compara URL e `sha256` |
| Escrita atômica (CA-03) | Nunca existe arquivo pela metade | grava num temporário e usa `os.replace` |
| Falha explícita (CA-03) | Erro para tudo e diz qual consulta | `IngestError` com nome e URL |

O `.meta.json` é gravado **por último**. Se o programa morrer no meio, o par fica incompleto e é
baixado de novo.

## Repetir ou desistir?

- Rede caiu, tempo esgotado, erro 429 ou 5xx: pode passar sozinho, então tenta de novo (até 3 tentativas).
- Erro 4xx: o pedido está errado; repetir não muda nada.
- Resposta inválida com código 200: **aconteceu de verdade** na primeira execução, numa das fatias
  da série 432. A execução seguinte funcionou. Agora a consulta é refeita antes de falhar.

## Por que os testes rodam sem rede

`compose.yaml` usa `network_mode: none` no serviço `test`. O teste não pode passar por sorte da
API, nem falhar porque o Banco Central está fora. A API de mentira também permite provocar erros
que não dá para pedir à de verdade.

## O ritmo: vermelho, verde

Os testes foram escritos primeiro e falharam (o módulo não existia). Depois veio o código. Um
teste que nunca falhou não prova que sabe pegar erro.

## Limite desta versão

`--refresh` substitui o arquivo antigo; não há histórico das coletas. Para anos encerrados isso
basta. Se um dia o ano corrente entrar, vale guardar uma cópia por coleta.

## Perguntas para você

1. O que acontece se o programa morrer entre gravar o `.json` e o `.meta.json`?
2. Por que as datas das consultas são fixas em vez de "até hoje"?
3. Por que não filtrar `baseCalculo = 0` já na ingestão?
