# Parte 8: observador da fábrica

## A ideia

A fábrica diz se a tarefa passou. O observador diz o que isso custou: quem fez o quê, em quanto
tempo, com quantos tokens e quanto foi retrabalho ([spec 004](../spec/004-observer.md)).

## Como ver

A fábrica gera a página sozinha. Abra `factory/runs/index.html` no navegador: enquanto há uma
execução em andamento, ela se recarrega a cada 5 segundos.

Depois de um merge, atualize a `main` e gere de novo, para a entrega passar a contar como aceita:

```bash
git pull
bash scripts/observer.sh
```

## Três decisões que valem estudar

**Quem mede não participa.** O observador fica em `observer/`, só lê os registros e roda num
contêiner sem rede e sem o token. Se ele quebrar, a fábrica avisa e continua.

**Aprovado não é aceito.** O gate é uma máquina; aceitar é a pessoa fazendo o merge. Por isso o
custo por entrega divide pelo que chegou à `main`, e soma também as execuções que falharam.

**Texto de agente não é confiável.** As críticas e as respostas são escritas por um modelo. Tudo é
escapado, e a página não executa JavaScript nem busca nada na internet.

## Limites

- Uma execução interrompida (janela fechada, máquina desligada) continua como "em andamento".
- Um merge do tipo *squash* ou *rebase* troca o commit, e a entrega deixa de ser reconhecida.
- O tempo que você leva para revisar não é medido.

## Para pensar

1. Por que "sem dado" é diferente de zero num relatório de custo?
2. Na primeira execução, o revisor respondeu por 70% do custo. O que você mediria antes de trocar
   o modelo dele?
3. Que número desta página faria você mudar alguma coisa na fábrica?
