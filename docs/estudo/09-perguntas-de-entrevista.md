# Perguntas de entrevista sobre este projeto

Responda em voz alta antes de ler a resposta. Uma boa resposta diz **o porquê** e **o preço** de
cada escolha, dá um exemplo e não afirma além da evidência.

## Repositório e Docker

**1. Por que fixar a imagem do Python por `sha256`, e qual é o preço?**
A etiqueta pode passar a apontar para outra imagem; o `sha256` identifica um conteúdo exato. O
preço é não receber atualizações sozinho, inclusive de segurança. A imagem do `uv` neste
`Dockerfile` está fixada só pela etiqueta, uma garantia mais fraca.

**2. Por que copiar os arquivos de dependência antes do código?**
Por causa do cache. O Docker refaz a primeira camada que mudou e todas as seguintes. Como as
dependências mudam pouco, mudar o código não obriga a baixá-las de novo.

**3. Por que o `uv.lock` vai para o git e o `.env` não?**
O `uv.lock` guarda versões exatas e hashes, e precisa ser compartilhado para todos instalarem o
mesmo. O `.env` guarda segredos, que são de cada pessoa.

**4. Um token foi parar num repositório público. Apagar o arquivo resolve?**
Não: ele continua no histórico. Revogue o token primeiro, gere outro, confira se o antigo foi
usado e só então limpe o histórico.

## Spec e gates

**5. Por que escrever os critérios de aceite antes do código?**
Depois, eles tendem a descrever o que o código faz, e não o que deveria fazer. Um erro vira
requisito.

**6. O que `docs/spec/aprovadas.txt` impede, e o que não impede?**
Impede mudar uma spec em silêncio. Não protege testes nem código, e quem muda a spec pode mudar o
hash no mesmo Pull Request. Ele torna a mudança visível; quem barra é a revisão.

**7. O gate mora no repositório. O que protege contra um PR que o enfraquece?**
Só a revisão humana: o check do GitHub roda o gate do próprio PR, então o verde não prova nada
nesse caso. Leia com atenção toda mudança em `scripts/`, `.github/` e `aprovadas.txt`.

## Dados

**8. Por que guardar o dado bruto?**
Para refazer a limpeza sem depender da fonte, que pode revisar um número ou sair do ar, e para
provar de onde cada resultado veio. O preço é mais espaço e mais uma camada.

**9. Qual a diferença entre teste de código e teste de dados?**
O de código roda sobre exemplos gravados, antes do merge, e acusa código quebrado. O de dados roda
sobre o que acabou de chegar, a cada execução, e acusa problema na fonte. Se a API mandar um mês a
menos, o exemplo gravado continua igual e o teste de código continua verde.

**10. Em 2021, o IPCA ficou 6,74 pontos acima do previsto com 12 meses de antecedência. O mercado
sempre subestima a inflação?**
Não dá para dizer "sempre". Um ano não mostra padrão, e 2021 foi um ano extremo (o maior erro em 12
meses foi em 2002, +7,78). Nos 25 anos, com 12 meses de antecedência o realizado ficou acima do
previsto em 16 e abaixo em 9; com 6 meses, 13 a 12; com 1 mês, 15 a 9, com 1 empate. Há inclinação
para subestimar em alguns horizontes, mas em 2025 o erro foi para o outro lado nos três. O projeto
mede o erro; não faz previsão nem explica a causa.

## Fábrica

**11. Por que o agente que implementa não pode editar o teste?**
Porque o caminho mais fácil para passar seria enfraquecer o teste em vez de corrigir o código. A
trava não basta: o código ainda pode decorar respostas ou sabotar a execução, por isso há o
revisor e a pessoa.
