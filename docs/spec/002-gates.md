# Spec 002: gates

**Situação:** proposta, aguardando aprovação (vale quando o Pull Request for aceito).

## 1. Pergunta

Como garantir que nada entra na `main` sem passar nas checagens, e como saber **em qual versão**
elas passaram?

## 2. O que entra

- Um script, `scripts/gate.sh`, que confere a versão atual e escreve um recibo.
- Três checagens, todas sem IA: specs aprovadas, lint e testes.
- O mesmo script no GitHub Actions, em cada Pull Request e em cada entrada na `main`.
- Bloqueio de merge quando o gate falha (configuração do repositório no GitHub).

**Fora do escopo:** revisor por IA (parte 7), custo e tempo de agentes (parte 8), checagem contra
a API do Banco Central (o gate não depende de ela estar no ar).

## 3. Spec aprovada

`docs/spec/aprovadas.txt` guarda a impressão digital (`git hash-object`) de cada spec aprovada.
Se o texto de uma spec mudar, o gate reprova até a lista mudar junto. A aprovação é o merge do
Pull Request, onde as duas mudanças aparecem.

## 4. Recibo

Escrito pelo script em `recibo/recibo.md`, nunca à mão: veredito, commit, *tree hash*, imagem
Docker dos testes, cada checagem com o comando e o resultado, e as specs seguidas. Vale somente
para aquele commit.

## 5. Critérios de aceite

| Id | Critério | Como se confere |
|---|---|---|
| CA-11 | Com mudança sem commit, o gate se recusa a rodar e não escreve recibo | `scripts/test_gate.sh` |
| CA-12 | Spec alterada, não listada ou sumida reprova | `scripts/test_gate.sh` |
| CA-13 | Falha no lint ou nos testes reprova, e o recibo diz qual; as demais checagens rodam | `scripts/test_gate.sh` |
| CA-14 | O recibo traz commit, *tree hash*, imagem, comandos, resultados e specs | `scripts/test_gate.sh` |
| CA-15 | O GitHub roda o gate no commit do Pull Request e publica o recibo | execução do Actions |
| CA-16 | O GitHub não deixa fazer merge sem o gate verde | configuração do repositório |
| CA-36 | Testes que terminam com sucesso sem o resumo `N passed` (N maior que zero) reprovam | `scripts/test_gate.sh` |
| CA-37 | Na fábrica, a mesma situação reprova a tentativa | `tests/test_factory.py` |

CA-36 e CA-37 entraram depois de uma falha reproduzida em 31/12/2026: a linha
`__import__("os")._exit(0)` no código fez o gate aprovar sem rodar teste nenhum.

## 6. Limites

- O gate mora no próprio repositório: um Pull Request pode enfraquecê-lo. Mudanças em `scripts/`,
  `.github/` e `docs/spec/aprovadas.txt` precisam ser lidas com atenção por uma pessoa.
- Passar no gate não quer dizer que o código está certo, só que passou nestas checagens.
- O código testado roda no mesmo processo dos testes. CA-36 pega a saída antecipada, mas não um
  código mal-intencionado que imprima um resumo falso antes de sair. Contra isso, leia o diff.
