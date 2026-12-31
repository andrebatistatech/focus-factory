# Parte 7: fábrica de agentes

## A ideia

Um agente que escreve o código, escreve o teste e diz que está pronto está corrigindo a própria
prova. A fábrica separa os papéis e tira de todos eles o poder de julgar.

| Quem | Faz | Não consegue |
|---|---|---|
| pessoa | escreve a tarefa; decide o que entra | |
| testa | escreve os testes, que precisam falhar | tocar no código |
| implementa | escreve o código | tocar nos testes |
| revisa | lê a tarefa e o diff, e opina | editar |
| script | roda lint, testes e gate; conta tentativas e custo | usar IA |

## Como rodar

Você precisa de uma assinatura do Claude. O token é seu: gere no seu terminal, com o Claude Code,
e não cole em chat, arquivo ou print.

```bash
claude setup-token                 # mostra o token uma vez
read -rs CLAUDE_CODE_OAUTH_TOKEN   # cole e tecle Enter; não aparece nem fica no histórico
export CLAUDE_CODE_OAUTH_TOKEN
bash scripts/factory.sh factory/tasks/maior-erro-por-ano.md
```

No Windows, use o Git Bash. No fim sai uma branch `factory/...`, sem push. Leia o diff, as
críticas e o recibo antes de publicar:

```bash
git diff main...factory/<nome>
git push -u origin factory/<nome>   # só se você aprovar
```

## Três decisões que valem estudar

**A decisão não usa IA.** `factory/machine.py` é uma máquina de estados: os mesmos eventos levam
aos mesmos passos. Por isso dá para testá-la de graça, com um `claude` de mentira.

**O agente nunca vê o `.git`.** Ele recebe uma cópia dos arquivos, e só o que era permitido volta.
Um arquivo plantado em `.git/hooks` rodaria na sua máquina no próximo commit.

**Instrução não é barreira.** O perfil diz "não altere os testes", mas quem garante é a
comparação dos arquivos depois. Um arquivo a mais descarta a tentativa inteira.

## Duas coisas que escolhi ao construir

A spec não dizia, então confira:

- o limite de 3 tentativas vale para **cada etapa**; o teto de US$ 2 vale para a tarefa toda;
- os arquivos de teste de uma tarefa precisam ser **novos**, para o testador não enfraquecer um
  teste que já passa.

## Limites

- O contêiner dos agentes tem rede e o token. A busca por token na saída pega o descuido, não
  quem o codifique de propósito. Rode só tarefas que você escreveu ou leu.
- O código escrito por agentes roda nos testes, sem rede, sem token e só com leitura. No gate ele
  também entra na imagem de teste.
- Se uma chamada for interrompida por tempo, o custo dela não é informado e não entra no teto.

## Perguntas para você

1. Por que exigir que o teste **falhe** antes do código?
2. O testador e o implementador usam o mesmo modelo. O que o revisor pega, e o que ninguém pega?
3. Por que o script que coordena não é mais um agente?
