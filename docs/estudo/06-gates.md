# Parte 6: gates

## A ideia

Até aqui, "os testes passaram" era uma frase minha na descrição do Pull Request. Na parte 3 eu
escrevi 16 testes onde eram 15. Um gate troca a frase por um registro que um **script** escreve.

## As três checagens (`scripts/gate.sh`)

| Checagem | O que pega |
|---|---|
| specs | o combinado mudou sem ninguém aprovar |
| lint (`ruff`) | erro visível sem rodar: import sobrando, linha enorme |
| testes | comportamento quebrado |

Nenhuma usa IA: dão o mesmo resultado sempre e não custam token. Um revisor por IA, na parte 7,
opina **depois** delas.

Na primeira execução o lint reprovou o código que já estava na `main`.

## Por que commit **e** tree hash

O commit identifica um ponto da história; o *tree hash*, o conteúdo dos arquivos. Um rebase muda
o primeiro sem mudar o segundo. Com mudança sem commit o gate se recusa a rodar, porque o recibo
apontaria para um conteúdo que não foi o testado.

## Quem testa o gate

Um gate que aprova tudo parece igual a um gate que funciona. `scripts/test_gate.sh` monta um
repositório descartável e um Docker de mentira, provoca cada falha e confere que ele reprova.

## O que o gate não faz

Ele mora no repositório que ele vigia. Quem abre o Pull Request pode mudá-lo. Por isso a
revisão humana continua, com atenção a `scripts/`, `.github/` e `docs/spec/aprovadas.txt`.

## Perguntas para você

1. Por que o Actions faz checkout do commit do Pull Request, e não da mesclagem com a `main`?
2. Um Pull Request muda uma spec e `aprovadas.txt` juntos. O gate passa. Isso é uma falha?
3. O que aconteceria se os testes consultassem a API do Banco Central de verdade?

## Uma falha que encontramos

Uma linha no código, `__import__("os")._exit(0)`, encerrava o processo dos testes com sucesso.
O gate só olhava o código de saída e aprovou sem rodar teste nenhum. O recibo mostrava
`testpaths: tests` onde deveria estar `104 passed`, e nada conferia isso.

Agora o gate exige o resumo do `pytest`. Isso pega o acidente, não um ataque: quem escreve o
código também pode imprimir um resumo falso. **Gate verde não substitui ler o diff.**
