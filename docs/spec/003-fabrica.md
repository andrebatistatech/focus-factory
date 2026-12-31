# Spec 003: fábrica de agentes

**Situação:** proposta, aguardando aprovação (vale quando o Pull Request for aceito).
Opções do Claude Code conferidas em `claude --help`, versão 2.1.358.

## 1. Pergunta

Como fazer agentes implementarem uma tarefa pequena deste projeto, sem que eles possam aprovar o
próprio trabalho, mexer nos gates ou gastar sem limite?

## 2. Decisões propostas

Estas são escolhas, não fatos. Mude o que quiser antes de aprovar.

| Tema | Proposta | Alternativa descartada |
|---|---|---|
| Quem planeja | uma pessoa escreve a tarefa | um agente planejador: mais custo, e o erro dele contamina os outros |
| Quem coordena | um script, sem IA | um agente supervisor: há relatos de que é a parte mais cara |
| Agentes | três: testa, implementa, revisa | dezenas de especialistas |
| Onde rodam | na sua máquina, dentro de Docker | no GitHub Actions: exigiria guardar credencial no repositório |
| Credencial | token do `claude setup-token`, passado por variável de ambiente | chave de API, que cobra por uso |
| Modelo | testa e implementa: `claude-haiku-5-5`, sobe para `claude-sonnet-5-6` após 2 falhas; revisa: `claude-sonnet-5-6` | o modelo mais forte para tudo |
| Limite | 3 tentativas e US$ 2 estimados por tarefa | sem teto |
| Quem publica | a fábrica para numa branch local; uma pessoa faz push e abre o PR | dar ao agente um token do GitHub |

## 3. Tarefa

Um arquivo em `factory/tasks/`, escrito por uma pessoa, com: o que fazer, critérios de aceite,
arquivos que o código pode tocar e arquivos de teste.

## 4. Fluxo

1. O script confere que a `main` está limpa e cria uma branch.
2. **Testa:** escreve os testes dos critérios. Eles precisam **falhar** antes do código.
3. **Implementa:** escreve o código até os testes e o lint passarem.
4. **Revisa:** com contexto limpo, lê a tarefa e o diff. Não edita nada.
5. **Implementa:** corrige cada crítica ou mostra com um teste que ela não procede.
6. O script roda o gate e entrega o recibo e as críticas. Uma pessoa decide.

Ao estourar tentativas ou custo, a fábrica para e diz onde parou. Nada é apagado.

## 5. O que cada agente pode

| Agente | Lê | Escreve | Pede uma pessoa quando |
|---|---|---|---|
| testa | o repositório | só os arquivos de teste da tarefa | o critério é ambíguo |
| implementa | o repositório | só os arquivos listados na tarefa | precisa de outro arquivo |
| revisa | a tarefa e o diff | nada | nunca: só opina |

- **Nenhum agente tem terminal nem acesso à internet por ferramenta.** Só ler, buscar e editar.
  Quem executa testes e lint é o script, num contêiner sem rede e sem o token.
- Ninguém escreve em `scripts/`, `.github/`, `docs/spec/`, `factory/`, `Dockerfile`,
  `compose.yaml`, `pyproject.toml` ou `uv.lock`. O script confere o diff, não confia no pedido.
- Os perfis dos agentes ficam em `factory/agents/`, versionados.
- O contêiner dos agentes recebe só a cópia do repositório, não a sua pasta pessoal.

## 6. Registro

Cada chamada de agente grava uma linha em `factory/runs/<execução>.jsonl`: agente, modelo,
início, duração, tokens, custo estimado, tentativa e resultado. A parte 8 lê esses arquivos.

## 7. Critérios de aceite

Os testes usam um `claude` de mentira: sem rede e sem custo.

| Id | Critério |
|---|---|
| CA-17 | Teste que já passa antes do código é recusado |
| CA-18 | Arquivo alterado fora do permitido para o agente reprova a etapa |
| CA-19 | Caminho protegido nunca é aceito, mesmo se a tarefa o listar |
| CA-20 | O revisor não consegue alterar arquivos |
| CA-21 | Ao atingir 3 tentativas ou o teto de custo, a fábrica para |
| CA-22 | O modelo só sobe depois de 2 falhas |
| CA-23 | Cada chamada gera uma linha no registro, inclusive as que falham |
| CA-24 | Sem token, a fábrica para antes de começar, e o token não aparece em nenhum arquivo |
| CA-25 | A fábrica não faz push nem abre PR |
| CA-26 | Uma tarefa real é concluída de ponta a ponta, com recibo aprovado |
| CA-38 | Chamada sem custo informado conta US$ 0,50 no teto; o registro continua sem o valor |
| CA-39 | Tarefa cujo arquivo de teste da revisão já existe é recusada |

CA-38 e CA-39 vieram de uma revisão externa do código, feita com o Gemini em 31/12/2026,
com cada achado reproduzido antes de ser aceito.

## 8. Primeira tarefa real (para o CA-26)

Acrescentar ao relatório uma seção com o ano de maior erro de cada indicador e horizonte. É
pequena, tem resposta conferível e mexe em um arquivo.

## 9. Limites

- O agente que testa e o que implementa podem ter o mesmo ponto cego. O revisor e a pessoa
  continuam necessários.
- Restringir ferramentas reduz o risco, não elimina: o contêiner dos agentes tem rede, para
  falar com o modelo, e o token. Rode só tarefas que você escreveu ou leu.
- O custo informado é uma estimativa do Claude Code, não a sua fatura.
- O registro mede a fábrica, não o seu tempo de revisão.
- A checagem de vazamento procura o token em texto puro. Codificado, invertido ou partido, ele
  passa.
- A defesa principal é o agente não conseguir ler o token. Em 31/12/2026, com o Claude Code
  2.1.358, `Read` e `Grep` recusaram `/proc/self/environ` e `/proc/1/environ`. Outros caminhos
  não foram testados, e o teste precisa ser refeito se a versão mudar.
