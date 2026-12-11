# THOTH_M3_IMPLEMENTATION_ROADMAP_v0.1 — Roteiro Faseado de Implementação do Marco M3 (`M3-F0` a `M3-F6`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M3` — Corpus PT-BR Licenciado, Tokenizador Próprio e Piloto Neural `1M`–`5M` Tokens  
**Baseline de entrada:** `0.7.0.dev9` (imutável; trabalho futuro isolado em `_M3_WORKSPACE/`)  
**Status atual:** **PLANEJAMENTO CONCLUÍDO — EXECUÇÃO BLOQUEADA ATÉ AUDITORIA INDEPENDENTE + GATE `D-008 + D-019 + D-020` + AUTORIZAÇÃO EXPRESSA DO RESPONSÁVEL.**

---

## 1. Fases Sequenciais e Portões de Aprovação

```mermaid
flowchart LR
    F0["M3-F0: Gate Jurídico D-008+D-019+D-020 & Workspace Isolado"]
    F1["M3-F1: Coleta Auditada por Item, LGPD/PII, Deduplicação & Splits"]
    F2["M3-F2: Tokenizador Próprio PT-BR (train-only) & Shards uint16"]
    F3["M3-F3: Benchmark de Pipeline I/O na T4 (M3-ABL-IO) & Regressões"]
    F4["M3-F4: Micro-Piloto 1M Tokens + Retomada Drive (EXP-N4)"]
    F5["M3-F5: Piloto Completo 5M Tokens (EXP-N3, EXP-N6b, M3-GEN-01 + Ablações)"]
    F6["M3-F6: Pacote de Evidências M3, Manifesto SHA-256 & Auditoria ChatGPT"]

    F0 --> F1 --> F2 --> F3 --> F4 --> F5 --> F6
```

| Fase | Escopo Técnico | Ambiente | Entregáveis & Testes Obrigatórios | Portão de Saída |
|---|---|---|---|---|
| **M3-F0** | Formalizar aprovação conjunta `D-008 + D-019 + D-020`; criar `_M3_WORKSPACE/` a partir de `0.7.0.dev9`; verificar `49/49` `M1.2`, `60/60` `DEV6` e `220/220` regressões acumuladas preservadas. | CPU local (zero GPU) | Ata de aprovação do gate jurídico + workspace Git limpo + log `220/220` regressões. | **Portão Humano `D-008 + D-019 + D-020` obrigatório** |
| **M3-F1** | Implementar coletor/auditor de licenças por item, filtro LGPD/PII, normalização UTF-8 NFC, deduplicação exata + MinHash LSH (`Jaccard >= 0.80`), split estratificado por documento (`85/10/5`) e auditoria anti-vazamento (`GATE-LEAK-01`). | CPU local (zero GPU) | `05_DATASETS/m3_ptbr_pilot_v0.1/`, `CORPUS_MANIFEST_SHA256.json`, relatório de amostragem PII (`>= 50` docs), `test.bin` selado por SHA-256. | **`0%` vazamento documental + `100%` licenças auditadas + aprovação humana do manifesto** |
| **M3-F2** | Treinar tokenizador Byte-Level BPE próprio (`V = 8.192`) exclusivamente sobre `train`; verificar `INV-TOK-01`..`04`; gerar shards binários `uint16` (`subword` e `byte`) e baselines estatísticos (unigrama + n-grama) em `val`. | CPU local (zero GPU) | `tokenizer_ptbr_v8192.json` + relatório de compressão/fertilidade PT-BR + `train_*.bin` / `val_*.bin` + baselines `val_bpb`. | **`100%` round-trip UTF-8 + `0` `<UNK>` + zero acesso a `val`/`test`** |
| **M3-F3** | Implementar loader `mmap` + telemetria `t_data_ms / t_fwd_bwd_ms / t_opt_ms` + reconciliação de contagem paramétrica; executar regressões locais + `M3-ABL-IO` (`100` passos) na Tesla T4 verificando remoção do gargalo de I/O e guardrail `F-09`. | CPU local + T4 curta (`< 10 min`) | Relatório `M3-ABL-IO` comparando `ms/step`, `tokens/s`, `bytes/s` e `MFU_approx` frente a `DEV6`. | **`t_data_ms < 15%` do passo + `0` OOM + `F-09` ativo** |
| **M3-F4** | Executar micro-piloto `1M` tokens + bateria completa `EXP-N4` (parada em passo `50`, gravação atômica local, cópia verificada por SHA-256 em `staging/` no Drive, reload integral e continuação `50..99`). | Tesla T4 (Colab Pro) | Logs `EXP-N4`, hashes SHA-256 local == Drive, curva inicial de `val_bpb` vs. unigrama. | **`EXP-N4` aprovado + zero `NaN`/instabilidade** |
| **M3-F5** | Executar piloto completo `5M` tokens (`EXP-N3` e `EXP-N6b`) em `A-Nano-Subword` e `A-Nano-Byte`; executar auditoria de generalização/memorização (`M3-GEN-01`) e ablações controladas autorizadas (`M3-ABL-TOK` / `M3-ABL-DOCMASK`). | Tesla T4 (Colab Pro) | Curvas completas `train_bpb`/`val_bpb` por domínio, métricas `bytes/s` e `tokens/s`, checkpoints em `staging/`, relatório `M3-GEN-01`. | **`val_bpb` supera unigrama nas duas variantes + `0` `NaN` + dentro do teto de créditos** |
| **M3-F6** | Consolidar pacote `07_EXPERIMENTS/M3_EVIDENCE_PACK_*`, manifesto SHA-256, logs brutos, relatório experimental e matriz de pendências para auditoria independente do ChatGPT. | CPU local | Pacote M3 completo e verificado por SHA-256 (sync Drive somente após autorização expressa). | **Submissão à auditoria independente — sem promoção a `releases/`** |

---

## 2. Proteção Contínua dos Baselines e Restrições de Governança

1. **Imutabilidade absoluta de `M1.2` (`0.7.0.dev3`), `M2-A` (`0.7.0.dev6`) e `M2-B` (`0.7.0.dev9`):** nenhum arquivo de `04_MEMORY/`, `09_INTEGRATION_RUNTIME/` ou `03_COGNITIVE_ARCHITECTURE/` deve ser alterado durante M3.
2. **Contrato `0.7.0-draft` preservado:** M3 não congela nem altera os JSON Schemas de `0.7.0-draft`.
3. **Zero mistura com `M4`–`M6`:** o split `test` permanece lacrado durante todo M3; a decisão sobre `A-Small` e `EXP-N8` (3 seeds) pertence a `M4`; a integração com `thoth_cognitive` pertence a `M5`.
4. **Projeto privado e proprietário (`D-019`):** nenhum dataset, tokenizador, checkpoint ou relatório é publicado externamente.
