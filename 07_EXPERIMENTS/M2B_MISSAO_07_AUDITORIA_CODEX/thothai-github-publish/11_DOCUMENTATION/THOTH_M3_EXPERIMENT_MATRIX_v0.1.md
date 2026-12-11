# THOTH_M3_EXPERIMENT_MATRIX_v0.1 — Matriz Completa de Experimentos, Generalização, Contaminação e Critérios de Aceite/Interrupção de M3

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M3` (Preparação Documental — Missão 06)  
**Baseline:** `0.7.0.dev9` / `M2-A 0.7.0.dev6`  
**Status:** **PROTOCOLOS PLANEJADOS — ZERO EXPERIMENTOS M3 EXECUTADOS.**

---

## 1. Matriz de Rastreabilidade dos Protocolos Obrigatórios de M3

| ID | Categoria | Objetivo & Variantes | Controle Comparativo | Métricas Obrigatórias | Critério de Aceite | Critério de Interrupção / Falha |
|---|---|---|---|---|---|---|
| **M3-DATA-01** | Governança / Jurídico | Auditoria por item (`D-008 + D-019 + D-020`), varredura PII (LGPD) e manifesto SHA-256 de `train`/`val`/`test`. | Rejeição automática de itens sem licença explícita ou com licença `SA`/`NC` (controle negativo). | `100%` itens com licença verificada; `0` PII na amostra auditada (`>= 50` docs); `0%` duplicação exata/quase-exata (`Jaccard >= 0.80`) entre splits. | Manifesto assinado/hasheado + `0%` vazamento documental + aprovação humana do gate. | Qualquer item sem licença válida, PII não filtrado ou vazamento documental `> 0%` **bloqueia imediatamente M3**. |
| **M3-TOK-01** | Tokenização (CPU) | Treinar Byte-Level BPE próprio (`V = 8.192`) exclusivamente no `train` split PT-BR; auditar invariantes `INV-TOK-01`..`04`. | Comparação diagnóstica contra `A-Nano-Byte` (`V = 260`) e baseline unigrama de bytes. | Reversibilidade `100%`, `0` `<UNK>`, taxa `bytes/token` (`p10/p50/média/p90`), fertilidade PT-BR, `active_vocab_ratio`. | `100%` round-trip UTF-8 NFC; `0` `<UNK>`; zero acesso a `val`/`test`. | Qualquer erro de round-trip, `<UNK>` em UTF-8 válido ou leitura de `val`/`test`. |
| **M3-ABL-IO** | Eficiência T4 (GPU) | Medir remoção do gargalo de alimentação `DEV6` (`mmap uint16` vs. gerador sintético CPU) em `100` passos na T4 (`B_eff=32, T=512`). | Baseline histórico `DEV6` (`~1.634 ms/step`, `MFU 1,36%`). | `t_data_ms`, `t_h2d_ms`, `t_fwd_bwd_ms`, `t_opt_ms`, `tokens/s`, `bytes/s`, `MFU_approx`, VRAM, RAM (`F-09`). | `t_data_ms < 15%` de `t_step_total_ms`; `0` OOM; guardrail `F-09` ativo e `passed=True`; sem fallback silencioso de `SDPA`. | `t_data_ms` dominante sem explicação, OOM ou violação `F-09`. |
| **`EXP-N3`** | Piloto PT-BR (`1M`–`5M` tokens) | Treinar `A-Nano-Subword` e `A-Nano-Byte` do zero (`seed=42`) no corpus PT-BR licenciado (`train` -> `val`). | Baseline estatístico **Unigrama** e **Bigrama/Trigrama (Kneser-Ney)** em bytes/tokens no mesmo `val` split. | `train_loss`, `val_loss`, **`val_bpb`**, `tokens/s`, **`bytes/s`**, quantis de bytes por batch, `MFU_approx`, VRAM, RAM. | Tendência líquida decrescente de `val_bpb`; `val_bpb` final **supera claramente** o baseline unigrama (e registrado frente a n-grama); `0` divergência. | `val_bpb` não supera unigrama, divergência de loss ou violação de orçamento GPU/RAM. |
| **`EXP-N4`** | Resiliência / Drive | Retomada atômica de checkpoint no Drive: `100` passos contínuos vs. pausa em `50` + save + cópia Drive + SHA-256 + reload integral + passos `50..99`. | Trajetória contínua (`0..99`) sob mesma seed e mesmos batches. | Paridade SHA-256 local == Drive; delta de `loss`, `lr`, `grad_scale` e cursor de dataset no passo `50`. | SHA-256 100% idêntico; zero salto anômalo; continuação consistente na tolerância CUDA documentada. | Corrupção de arquivo, perda de estado de otimizador/scaler/cursor ou divergência abrupta pós-retomada. |
| **`EXP-N6b`** | Estabilidade Numérica | Monitorar FP16 AMP + `GradScaler` ao longo de todo o piloto real `1M`–`5M` tokens em texto PT-BR. | Referência FP32 curta (`50` passos iniciais) sobre os mesmos batches reais. | `grad_norm`, `grad_scale`, contagem e fração de *skipped steps*, `NaN`/`Inf`. | `0` `NaN`/`Inf` persistentes; *skipped steps* `< 2%` após warm-up; `grad_scale` estável sem colapso monotônico. | `NaN`/`Inf` em pesos, colapso de `grad_scale <= 1.0` ou `*skipped steps* > 5%` persistente -> abortar e investigar (ex.: ablação `M3-M08` z-loss). |
| **M3-GEN-01** | Generalização, Memorização & Contaminação | Medir: (1) gap `val_bpb - train_bpb` ao longo das épocas; (2) sonda de memorização verbatim (prefixos de `64` bytes de `train` vs. `val` com decodificação gulosa); (3) sobreposição residual de `13`-gramas `train` vs. `val`. | Comparação direta `train` vs. `val` e `val` por domínio (`Legislação`, `SciELO`, `Literatura`). | `gap_bpb`, taxa de reprodução verbatim exata (`%`), `val_bpb` estratificado por domínio, relatório de `13`-gramas. | `val_bpb` melhora em todos os domínios do `val`; memorização registrada honestamente; zero acesso ao `test` split (lacrado para `M4`/`EXP-N5`). | Memorização severa com degradação contínua de `val_bpb` (aciona *early stopping*) ou qualquer acesso ao `test` split. |
| **M3-ABL-TOK** *(Opcional)* | Ablação Matemática (`M3-M05`) | Comparar Unigram LM (`V=8.192`) vs. Byte-Level BPE (`V=8.192`) no mesmo piloto (`1M`–`2M` tokens, mesma seed). | Baseline Byte-Level BPE (`EXP-N3`). | `val_bpb`, `bytes/token`, fertilidade PT-BR, `bytes/s`. | Adotar Unigram apenas se ganhar em `val_bpb` de forma reproduzível sem perda de reversibilidade UTF-8. | Empate técnico ou regressão -> manter Byte-Level BPE. |
| **M3-ABL-DOCMASK** *(Opcional)* | Ablação Matemática (`M3-M07`) | Comparar máscara causal de fronteira de documento vs. empacotamento contínuo com `<EOS>` na T4. | Empacotamento contínuo `<EOS>` (`EXP-N3`). | `val_bpb`, `ms/step`, backend `SDPA` efetivo (`EFFICIENT_ATTENTION` obrigatório). | Adotar somente se reduzir `val_bpb` sem degradar backend `SDPA` nem causar regressão severa de throughput. | Fallback para `MATH` ou regressão líquida -> descartar. |

---

## 2. Regras Duras de Interrupção Automática (*Kill-Switches*) em M3

Qualquer execução na Tesla T4 será interrompida automaticamente (salvando logs brutos e métricas parciais até o ponto de parada) se ocorrer qualquer uma das condições:
1. **Violação do guardrail ativo de RAM (`F-09`):** `ABORTED_RAM_GUARDRAIL` -> `passed = False`.
2. **OOM de VRAM ou fallback silencioso de `SDPA`:** encerramento fail-closed imediato.
3. **Divergência numérica:** `loss` em `NaN`/`Inf` por `>= 3` passos consecutivos ou aumento `> 2,0x` sobre `L0`.
4. **Overfitting / degradação em validação:** *early stopping* se `val_bpb` piorar por `3` avaliações consecutivas (preservando o checkpoint `best_val_bpb`).
5. **Teto de orçamento Colab Pro:** interrupção cooperativa antes de exceder o limite de horas/unidades de computação previamente autorizado pelo responsável.

---

## 3. O Que Permanece Explicitamente Adiado para M4 e M5

- **`EXP-N8` completo (3 seeds + pareamento integral de contexto médio em bytes) e decisão sobre `A-Small` (`~31,99M`):** marco **`M4`**.
- **`EXP-N5` (avaliação única no `test` split congelado):** marco **`M4`**.
- **`EXP-I1`–`EXP-I5b` (integração `THOTH NEURAL + thoth_adapter + THOTH COGNITIVE` e medição de economia de tokens/capacidade cognitiva integrada):** marco **`M5`**.
