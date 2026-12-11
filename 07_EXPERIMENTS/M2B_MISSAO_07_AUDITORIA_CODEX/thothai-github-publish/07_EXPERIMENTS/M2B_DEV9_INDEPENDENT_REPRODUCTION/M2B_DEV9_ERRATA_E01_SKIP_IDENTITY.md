# THOTH.ai — Errata Separada DEV9 (`0.7.0.dev9`) — E-01: Identidade dos 2 Skips da Suíte Wheel

**Natureza:** errata documental. Nenhum dos 15 arquivos canônicos DEV9 foi modificado; hashes originais permanecem válidos.

## Divergência
- `M2B_DEV9_FINAL_APPROVAL_MATRIX.md` (SHA-256 `AC22674D1ADFB27073CEFAAE81B696C1613E35FF835026942534EE29D9F16FBA`), linha da Suíte 4, cita como skips esperados `test_f06_readme` e `test_m12_sqlite_schema_file`. **Essa identificação está incorreta.**
- O log bruto `M2B_DEV9_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log` (SHA-256 `7CC346EE5D595C81A319C16AFC531A1B6BC3F4E3CECF19566DDF0BBAE5C5CA0B`) registra os skips reais:

| Teste (skip real) | Motivo registrado no log |
| :--- | :--- |
| `test_m1_1_regressions.py::test_m1_r02_lockfiles_are_strict_utf8_without_bom` | Lockfiles são artefatos da raiz do repositório, fora do site-packages do wheel instalado |
| `test_dev8_corrective_regressions.py::test_dev8_c04_honest_rss_measurement_never_fake_zero` | Diretório `scripts` fora do site-packages do wheel instalado |

## Correção
- Contagem inalterada: `172` coletados, `170 passed`, `2 skipped`, `53 warnings`. Apenas a **identidade** dos 2 skips estava errada na matriz.
- Ambos os testes são executados e aprovados nas suítes com checkout (Windows `172`, Linux Alpine `172`, Ubuntu `220`), logo não há cobertura perdida.
- Fonte de verdade: o log bruto. A matriz canônica permanece preservada sem alteração.

---

## E-02 — Lockfile ubuntu24 sem setuptools (observado na reprodução limpa)
- Na reprodução em venv novo, python -m pip check reportou: 	orch 2.15.0+cpu requires setuptools, which is not installed.
- Causa: o gerador do lockfile exclui pip, setuptools e wheel por construção. O lockfile fixa 30 dependências (32 linhas nao comentadas incluindo torch, conforme log) e nao fixa setuptools.
- Impacto: nenhum nos testes (16 e 220 aprovados). Para um pip check limpo, instalar setuptools separadamente. Lockfile e pacote DEV9 nao foram alterados.

## E-03 — Linha de diagnostico com erro de aspas (nao e falha de teste)
- O log da reproducao contem NameError: name 'cuda_available' is not defined, causado por aspas internas removidas na minha linha de diagnostico do script de execucao. Nao ha relacao com o codigo DEV9 nem com pytest.
- Diagnostico refeito no mesmo venv: 	orch 2.15.0+cpu cuda_available False cuda_build None py 3.12.3 (CPU apenas, zero GPU).
