# Recibo: APROVADO

- commit: `15e99235b90e61f6f5ebe034c3fa669c103916a8`
- tree: `7cfcab25d200a5f0a1556fe46df5849aa8be62dd`
- imagem dos testes: `sha256:858e0321d68bd76394fbc71298263f20eb263026411c499f814690e13291bc5d`

| Checagem | Resultado | Comando | Última linha |
|---|---|---|---|
| specs | passou | `check_specs` | all specs match the approved versions |
| lint | passou | `docker compose run --rm --build test ruff check --no-cache src tests factory` | All checks passed! |
| testes | passou | `docker compose run --rm --build test` | ============================== 86 passed in 1.13s ============================== |

## Specs seguidas

- `docs/spec/001-acerto-do-focus.md` `9105f35eabf018eeb020d13b973f67d404a904e1`
- `docs/spec/002-gates.md` `53b5e6585f20a1f6e92f9b6013ffe6f6bf69f560`
- `docs/spec/003-fabrica.md` `f81b7bbd791b8b05d203899af9800818392bbe95`

Vale somente para o commit acima. Gerado por `scripts/gate.sh`.
