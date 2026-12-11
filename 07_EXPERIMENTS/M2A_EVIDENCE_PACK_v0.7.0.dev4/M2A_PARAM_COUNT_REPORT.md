# THOTH.ai — Relatório de Contagem Paramétrica Real (`M2-A` / `0.7.0.dev4`)

**Documento:** `M2A_PARAM_COUNT_REPORT.md`  
**Pacote:** `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/`  
**Data:** 08/12/2026  
**Versão técnica:** `0.7.0.dev4` | **Versão contratual:** `0.7.0-draft` (preservada)  
**Método de medição:** Contagem dinâmica real executada sobre os tensores efetivos de `ThothGPTModern.parameter_audit()` e confirmada contra `sum(p.numel() for p in model.parameters())` no PyTorch `2.15.0+cpu` (`EXP-N1` CPU, `test_param_counts.py` verde — zero constantes fixas copiadas).

---

## 1. Contagens Paramétricas Reais Medias (`A-Nano-Subword` e `A-Nano-Byte`)

| Grandeza Medida Dinamicamente | `A-Nano-Subword` (Medido) | `A-Nano-Byte` (Medido) | Meta Analítica (`REV7.1` / `v0.2-draft`) | Status |
| :--- | ---: | ---: | :--- | :--- |
| `d_model` / `L` / `H` / `H_kv` / `d_head` / `d_ff` / `T` | `384 / 6 / 6 / 6 / 64 / 1024 / 512` | `384 / 6 / 6 / 6 / 64 / 1024 / 512` | Idêntica | **EXATO** |
| Vocabulário (`V`) | `8192` | `260` | `8192` / `260` | **EXATO** |
| `tie_embeddings` (`lm_head.weight is tok_emb.weight` + `data_ptr()`) | `True` (verificado) | `True` (verificado) | Obrigatório `True` | **VERIFICADO** |
| Parâmetros de viés (`bias_param_count`) | `0` | `0` | `0` | **EXATO** |
| Parâmetros não treináveis (`non_trainable_param_count`) | `0` | `0` | `0` | **EXATO** |
| `P_bloco_mha_matmul` (por bloco `0..5`) | `589824` | `589824` | `589824` | **EXATO** |
| `P_bloco_ffn_matmul` (por bloco `0..5`) | `1179648` | `1179648` | `1179648` | **EXATO** |
| **`P_bloco_matmul`** (por bloco `0..5`) | **`1769472`** | **`1769472`** | `1769472` | **EXATO** |
| `P_bloco_rmsnorm` (por bloco `0..5`) | `768` | `768` | `768` | **EXATO** |
| **`P_bloco_total`** (por bloco `0..5`) | **`1770240`** | **`1770240`** | `1770240` | **EXATO** |
| `N_non_emb_matmul` (`6 * 1769472`) | `10616832` | `10616832` | `10616832` | **EXATO** |
| **`N_rmsnorm`** (`(2 * 6 + 1) * 384`) | **`4992`** | **`4992`** | `4992` | **EXATO** |
| **`N_non_emb`** (`10616832 + 4992`) | **`10621824`** | **`10621824`** | `10621824` | **EXATO** |
| `N_emb` (`V * 384`, contado 1 única vez) | `3145728` | `99840` | `3145728` / `99840` | **EXATO** |
| `N_other_non_matmul_trainable` | `0` | `0` | `0` | **EXATO** |
| **`N_matmul_total`** (`N_total - N_rmsnorm`) | **`13762560`** | **`10716672`** | `13762560` / `10716672` | **EXATO** |
| **`N_total`** (`sum(p.numel() for p in model.parameters())`) | **`13767552`** | **`10721664`** | `13767552` / `10721664` | **EXATO** |
| Identidade `N_total == N_matmul_total + N_rmsnorm + N_other` | `True` (`reconciled=True`) | `True` (`reconciled=True`) | Obrigatória | **RECONCILIADO** |

---

## 2. Particionamento de `weight_decay` no `AdamW` (Verificado em `test_param_counts.py`)

- **Grupo com `weight_decay = 0.1` (`2D` não-embedding):** exatamente `10.616.832` parâmetros (todas as matrizes lineares dos 6 blocos Transformer).
- **Grupo com `weight_decay = 0.0` (`1D` `RMSNorm` + `tok_emb.weight`):** exatamente `3.150.720` parâmetros em `A-Nano-Subword` (`3.145.728 + 4.992`) e `104.832` em `A-Nano-Byte` (`99.840 + 4.992`).
- **Soma dos grupos:** exatamente igual a `N_total` em ambas as variantes, sem duplicação de `lm_head.weight`.

---

## 3. Evidências Brutas Associadas

- `cpu_logs/exp_n1_cpu_a_nano_subword.json`
- `cpu_logs/exp_n1_cpu_a_nano_byte.json`
- `cpu_logs/M2A_PYTEST_WINDOWS_PY315.log` (`test_param_counts.py`: 5/5 testes verdes)
