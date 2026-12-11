# THOTH.ai — Especificação de Planejamento do Marco M2-A (Núcleo Neural Puro Sintético) — Revisão v0.2-draft

**Documento:** `THOTH_M2A_PLANNING_SPEC_v0.2-draft.md`  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.2-draft.md`  
**Data:** 08/12/2026  
**Missão:** `M2-A.1` — Refinamento Final da Especificação do Núcleo Neural (pós-auditoria independente de `v0.1-draft`)  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Versão contratual vigente:** `0.7.0-draft` (**mantida sem congelamento automático**)  
**Versão técnica recomendada para a futura implementação M2-A:** `0.7.0.dev4` (evolução sequencial do baseline aceito `M1.2` / `0.7.0.dev3`)  
**Estado:** Especificação de planejamento revisada para auditoria independente e deliberação humana (**ZERO código implementado; ZERO dependência instalada; ZERO dataset baixado; ZERO experimento funcional executado**)  
**Base normativa vinculante:** `ATA_M0` (`00_FOUNDATION/`), `REV7.1` (`_WORKCOPY_MISSAO_01_REV7.1/`), Adendo Formal (`01_RESEARCH/THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`), Registro de Encerramento M1 (`11_DOCUMENTATION/THOTH_M1_TECHNICAL_CLOSURE_RECORD_v1.0.md`) e baseline aceito `M1.2` (`0.7.0.dev3`)  
**Preserva sem alteração:** `11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.1-draft.md`, `11_DOCUMENTATION/THOTH_M1_TECHNICAL_CLOSURE_RECORD_v1.0.md`, `M1`, `M1.1`, `M1.2` e `REV1`–`REV7.1`.

> **Declaração epistêmica obrigatória:** Esta revisão `v0.2-draft` é **exclusivamente documental**. Nenhum teste unitário, benchmark de CPU, experimento em GPU T4 ou treinamento sintético de `M2-A` foi executado até o momento. Todos os valores novos introduzidos para fechar os achados `B01`–`B05` são explicitamente marcados como **`PROPOSTA EXPERIMENTAL (M2-A.1 — não validada empiricamente)`**, distinguindo-se dos requisitos já aprovados como **`NORMATIVO (REV7.1 / ATA_M0)`**.

---

## 1. Objetivo Oficial e Escopo Normativo de M2-A

Conforme `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`, `THOTH_NEURAL_DESIGN_v0.7.md`, `THOTH_EXPERIMENT_PLAN_v0.7.md` e a `ATA_M0` (`D-003`, `D-007`, `D-009`, `D-010`, `D-011`, `D-018`, `D-019`, `D-020`, `D-021`, `D-022`), o marco **M2-A** tem como objetivo oficial:

1. Implementar o núcleo neural estatístico puro **`Thoth-GPT-Modern`** exclusivamente nas duas variantes aprovadas da família `A-Nano` (`A-Nano-Subword` e `A-Nano-Byte`), dedicado unicamente à modelagem de linguagem causal pura (predição do próximo token), sem qualquer extração estruturada acoplada (`D-007`, `D-017`).
2. Garantir inicialização do zero sob semente registrada (`INV-01` / `D-003`), com **zero pesos pré-treinados externos** e **zero APIs externas de IA** como núcleo.
3. Validar arquitetura, causalidade, otimização sintética, estabilidade numérica `FP16 AMP` vs `FP32` e comportamento em hardware real (CPU local e GPU NVIDIA T4 `sm_75` no Google Colab) exclusivamente sobre **dados 100% sintéticos (ZERO corpus real)** mediante `test_param_counts()`, `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7`.
4. Produzir evidências empíricas auditáveis sem presumir viabilidade prévia (`D-011`) e **sem conceder autorização automática para `M3`**, preservando integralmente os 104 testes e os contratos `0.7.0-draft` do baseline aceito `M1.2`.

### 1.1 Exclusões Estritas de Escopo (Proibidas em M2-A)

- Proibida implementação ou execução de **`A-Small`** (`31.990.272` parâmetros — reservado a `M4` após evidências de `M3`, conforme `D-009`).
- Proibido qualquer download, ingestão, curadoria, tokenização ou treinamento em **corpus real** (`M3` e `05_DATASETS/` permanecem bloqueados até gate conjunto `D-008 + D-019 + D-020` e autorização expressa).
- Proibida execução de `EXP-N3`, `EXP-N4`, `EXP-N6b` (`M3`), `EXP-N5` ou `EXP-N8` (`M4`).
- Proibida implementação do motor cognitivo (`M2-B`), do adaptador estruturado/orquestrador (`M5`) ou escrita na Memória Semântica/Episódica (`INV-02`, `write_autonomy_enabled = false`).
- Proibida promoção de qualquer artefato para `10_CHECKPOINTS_RELEASES/releases/` (reservado a `M6`, conforme `D-021`).

---

## 2. Arquitetura Neural e Configuração Completa (Resolução `B01`)

### 2.1 Variantes Aprovadas e Decomposição Paramétrica Exata

O modelo `Thoth-GPT-Modern` é um Transformer Decoder-Only Pre-Norm sem vieses lineares (`bias = False` em todas as projeções lineares e na cabeça de linguagem), com `RMSNorm` em `FP32`, `RoPE` em `FP32`, atenção multi-cabeça causal (`MHA`) via `PyTorch SDPA`, FFN `SwiGLU` (3 projeções sem viés) e **embeddings compartilhados obrigatórios (`tie_embeddings = true`, `W_lm = W_emb^T`)**.

> **Nota epistêmica (`ATA_M0` `D-009`):** As contagens abaixo são metas analíticas exatas da arquitetura especificada e somente serão declaradas validadas após execução real e verde de `test_param_counts()` na futura implementação de `M2-A`.

| Parâmetro / Grandeza | `A-Nano-Subword` | `A-Nano-Byte` | Classificação |
| :--- | ---: | ---: | :--- |
| Família arquitetural | `Thoth-GPT-Modern` (Decoder-Only) | `Thoth-GPT-Modern` (Decoder-Only) | `NORMATIVO (REV7.1)` |
| `d_model` | `384` | `384` | `NORMATIVO (REV7.1)` |
| Camadas (`L`) | `6` | `6` | `NORMATIVO (REV7.1)` |
| Cabeças de atenção (`H`) | `6` | `6` | `NORMATIVO (REV7.1)` |
| Cabeças KV (`H_kv`) | `6` | `6` | `NORMATIVO (REV7.1)` |
| Dimensão por cabeça (`d_head = d_model / H`) | `64` | `64` | `NORMATIVO (REV7.1)` |
| Dimensão FFN SwiGLU (`d_ff`) | `1024` | `1024` | `NORMATIVO (REV7.1)` |
| Vocabulário (`V`) | `8192` | `260` | `NORMATIVO (REV7.1)` |
| Contexto nominal (`T`) | `512` | `512` | `NORMATIVO (REV7.1)` |
| Embeddings compartilhados (`tie_embeddings`) | **`true` (Obrigatório)** | **`true` (Obrigatório)** | `NORMATIVO (REV7.1 / INV)` |
| Projeções com viés (`bias`) | `false` (`0` parâmetros de viés) | `false` (`0` parâmetros de viés) | `NORMATIVO (REV7.1)` |
| `P_bloco_mha_matmul` (`4 * d_model^2`) | `589824` | `589824` | `NORMATIVO (Analítico)` |
| `P_bloco_ffn_matmul` (`3 * d_model * d_ff`) | `1179648` | `1179648` | `NORMATIVO (Analítico)` |
| **`P_bloco_matmul`** (`P_bloco_mha_matmul + P_bloco_ffn_matmul`) | **`1769472`** | **`1769472`** | `NORMATIVO (Analítico)` |
| `P_bloco_rmsnorm` (`2 * d_model`) | `768` | `768` | `NORMATIVO (Analítico)` |
| **`P_bloco_total`** (`P_bloco_matmul + P_bloco_rmsnorm`) | **`1770240`** | **`1770240`** | `NORMATIVO (Analítico)` |
| `N_non_emb_matmul` (`L * P_bloco_matmul`) | `10616832` | `10616832` | `NORMATIVO (Analítico)` |
| **`N_rmsnorm`** (`(2 * L + 1) * d_model`) | **`4992`** | **`4992`** | `NORMATIVO (REV7.1)` |
| **`N_non_emb`** (`L * P_bloco_total + d_model`) | **`10621824`** | **`10621824`** | `NORMATIVO (REV7.1)` |
| `N_emb` (`V * d_model`, contado exatamente 1 vez) | `3145728` | `99840` | `NORMATIVO (REV7.1)` |
| `N_other_non_matmul_trainable` | `0` | `0` | `NORMATIVO (REV7.1)` |
| **`N_matmul_total`** (`N_emb + N_non_emb_matmul`) | **`13762560`** | **`10716672`** | `NORMATIVO (REV7.1)` |
| **`N_total`** (`N_emb + N_non_emb`) | **`13767552`** | **`10721664`** | `NORMATIVO (REV7.1)` |

**Invariantes algébricos verificados obrigatoriamente por `ThothGPTModern.parameter_audit()` e `test_param_counts.py`:**
1. `N_non_emb == N_non_emb_matmul + N_rmsnorm` (`10621824 == 10616832 + 4992`);
2. `N_total == N_matmul_total + N_rmsnorm + N_other_non_matmul_trainable` (`13767552 == 13762560 + 4992 + 0` e `10721664 == 10716672 + 4992 + 0`);
3. **`tie_embeddings = true` como invariante obrigatório:** `ThothModelConfig` rejeita `tie_embeddings = False` com `ValueError` em `M2-A`; na instância do modelo, `model.lm_head.weight is model.tok_emb.weight` e `model.lm_head.weight.data_ptr() == model.tok_emb.weight.data_ptr()`, garantindo contagem única em `model.parameters()`.

### 2.2 Tabela Completa de Hiperparâmetros, Inicialização e Determinismo

Cada parâmetro abaixo indica expressamente sua origem normativa (`NORMATIVO`) ou caráter de **`PROPOSTA EXPERIMENTAL (M2-A.1 — não validada empiricamente)`** e sua justificativa técnica:

| Parâmetro | Valor Especificado em `M2-A` | Classificação | Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `rope_theta` | `10000.0` (base padrão RoPE em `FP32`: `inv_freq = 1.0 / (theta ** (2i / d_head))`, `i = 0..31`) | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Base canônica de Su et al. (2021) adequada para contexto curto `T = 512`, sem distorção de frequências necessária apenas em janelas muito longas (`>= 8k`). Buffers `cos`/`sin` não treináveis (`0` parâmetros). |
| `norm_eps` | `1e-5` (em `RMSNorm`: `x * rsqrt(mean(x^2) + norm_eps) * gamma`, executado em `FP32`) | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Piso conservador de estabilidade numérica em `FP32` que evita divisão por valores próximos de zero sob escalonamento `FP16 AMP` sem introduzir viés relevante em ativações típicas. |
| `learning_rate` (`EXP-N2` overfit) | `1e-3` (constante) | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Taxa padrão de diagnóstico rápido para memorização de micro-lote fixo (`4` sequências) em modelos de `10M`–`14M` parâmetros com `AdamW` e `wd = 0`. |
| `learning_rate` (`EXP-N6a` e `EXP-N7`) | `3e-4` (pico) com mínimo `3e-5` (`0.1 * lr_pico`) | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Valor conservador padrão para Transformers de `10M`–`14M` com `AdamW`, reduzindo risco de divergência na rampa inicial sob `FP16 AMP`. |
| `scheduler` e `warmup_steps` | `EXP-N2`: constante (`warmup = 0`). `EXP-N6a` (`200` passos): warmup linear de `20` passos (`10%`) + decaimento cosseno até `3e-5`. `EXP-N7`: warmup linear de `20` passos + decaimento cosseno até `3e-5` ao longo do horizonte da corrida. | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Isola otimização pura no overfit (`EXP-N2`) e exercita tanto o regime de aquecimento sob `GradScaler` quanto o decaimento realista em `EXP-N6a`/`EXP-N7`. |
| `dropout` | `0.0` em todos os protocolos de `M2-A` (`EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7`); campo configurável `dropout in [0.0, 0.5)` no `config.py` com padrão `0.0` | `NORMATIVO (EXP-N2)` / `PROPOSTA EXPERIMENTAL (EXP-N6a, EXP-N7)` | Obrigatório `0.0` em causalidade e overfit (`REV7.1`); fixado em `0.0` também em `EXP-N6a` para eliminar ruído estocástico na comparação direta `FP16 vs FP32` e manter `EXP-N7` limpo. |
| `AdamW` (`beta1`, `beta2`, `weight_decay`, `eps`) | `beta1 = 0.9`, `beta2 = 0.95`, `weight_decay = 0.1` (`0.0` em `EXP-N2`), **`eps = 1e-8`**; **exclusão explícita de `weight_decay` para parâmetros 1D (`RMSNorm.weight`) e embeddings (`W_emb`)** | `beta1/beta2/wd`: `NORMATIVO (REV7.1)`; `eps = 1e-8`: `PROPOSTA EXPERIMENTAL (M2-A.1)` | Estados `m`, `v` e pesos mestres do `AdamW` permanecem em `FP32` sob `PyTorch AMP + GradScaler`, tornando `eps = 1e-8` numericamente seguro (sem underflow de `FP16` no denominador do otimizador). |
| `gradient_clipping` | L2 global `max_norm = 1.0`, executado **obrigatoriamente após `scaler.unscale_(optimizer)`** e antes de `scaler.step(optimizer)` | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Contém picos espúrios de norma no início do treino sintético; a norma `grad_norm_pre_clip` é sempre registrada em log antes do recorte. |
| Inicialização dos pesos aleatórios | Matrizes lineares (`W_q`, `W_k`, `W_v`, `W_o`, `W_gate`, `W_up`, `W_down`) e `W_emb`: distribuição aleatória `Normal(mean = 0.0, std = 0.02)` sob `seed` registrada | `NORMATIVO (REV7.1 / D-003)` | Cumpre `INV-01` (inicialização do zero sem pesos externos) e mantém variância controlada dos logits iniciais. |
| Escala residual | Multiplicação do desvio-padrão das projeções de saída residuais (`W_o` e `W_down`) por `1 / sqrt(2 * L) = 1 / sqrt(12) = 0.2886751346`, produzindo `std_res = 0.02 / sqrt(12) = 0.0057735027` | `NORMATIVO (REV7.1)` | Estabiliza o crescimento da variância ao longo do fluxo residual com `2 * L = 12` sub-blocos em `L = 6` camadas. |
| Inicialização determinística de `RMSNorm` | Todos os `13` vetores 1D `gamma` (`4.992` parâmetros) inicializados **deterministicamente em `1.0` (`torch.ones`)** | `ESCLARECIMENTO NORMATIVO / PROPOSTA M2-A.1` | **Distinção explícita obrigatória:** escalas de `RMSNorm` não são inicializadas aleatoriamente (valores centrados em zero colapsariam as ativações). A auditoria `EXP-N1` valida aleatoriedade nos pesos matriciais/embeddings e igualdade exata `== 1.0` em `RMSNorm.weight`. |
| `batch_size` (`B_micro`) e `gradient_accumulation` (`G_acc`) | `EXP-N1`: `B_micro = 4, G_acc = 1, T = 256` (sem treino). `EXP-N2` (causal): `B_micro = 2, T = 64`. `EXP-N2` (overfit): `B_micro = 4, G_acc = 1, B_eff = 4, T = 256`. `EXP-N6a`: `B_micro = 4, G_acc = 1, B_eff = 4, T = 256`. `EXP-N7` (T4): `B_micro = 8, G_acc = 4, B_eff = 32, T = 512` *(plano de ajuste seguro: `B_micro = 4, G_acc = 8` mantendo `B_eff = 32` se houver pressão de memória)*. `EXP-N7` (CPU smoke): `B_micro = 2, G_acc = 1, B_eff = 2, T = 128`. | `EXP-N2`: `NORMATIVO (REV7.1)`; demais: `PROPOSTA EXPERIMENTAL (M2-A.1)` | Em `EXP-N7` (T4), `B_eff = 32` com `T = 512` representa `16.384` tokens/step efetivos, exercitando acumulação real de gradientes e ocupação útil da T4 sem depender de estimativas não medidas. |
| Sementes (`seeds`) | `seed = 42` (principal de pesos), `seed_alt = 1337` (divergência `EXP-N1`), `data_seed = 20260712` (desacoplada para geração sintética de lotes) | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Desacoplar `seed` de pesos e `data_seed` de lotes impede interferência cruzada entre chamadas de PRNG e garante lotes idênticos entre CPU e GPU. |
| Política de determinismo | **Nível 1 (Exato):** CPU, testes unitários, `EXP-N1` e `EXP-N2` causal executam com `torch.use_deterministic_algorithms(True)`, `cudnn.deterministic = True`, `cudnn.benchmark = False` e lotes sintéticos gerados exclusivamente em CPU via `torch.Generator(device="cpu")`. **Nível 2 (Reprodutibilidade controlada CUDA):** em `EXP-N6a` e `EXP-N7` na T4, registrar `CUBLAS_WORKSPACE_CONFIG=:4096:8`, sementes e versões; quando `EFFICIENT_ATTENTION` backward em CUDA não for bit-a-bit determinístico, registrar explicitamente essa propriedade sem desativar a medição real do kernel, avaliando equivalência dentro das tolerâncias numéricas da Seção 5. | `PROPOSTA EXPERIMENTAL (M2-A.1)` | Evita falsas promessas de determinismo bit-a-bit em kernels CUDA não-determinísticos de backward enquanto impõe determinismo rigoroso onde ele é matematicamente exigido (causalidade FP32 e testes unitários). |

### 2.3 Matriz de Precisão por Operação (FP32 vs FP16 AMP na T4 `sm_75`)

| Componente / Operação | Modo Referência (`CPU` / `FP32`) | Modo Misto T4 (`FP16 AMP + GradScaler`) | Regra de Implementação |
| :--- | :--- | :--- | :--- |
| Pesos mestres (`parameters()`) e estados `AdamW` (`m`, `v`) | `FP32` | `FP32` | Nunca converter pesos mestres do modelo para `FP16` via `.half()`. |
| Lookup `tok_emb(input_ids)` | `FP32` | `FP32` -> cast sob `autocast` nas projeções | Mantém master embedding em `FP32`. |
| `RMSNorm` (bloco e final) | `FP32` | **`FP32` obrigatório** | Cast explícito `x.float()` dentro de `RMSNorm.forward()`, retornando ao dtype de entrada após normalização (`REV7.1`). |
| `RoPE` (`inv_freq`, `cos`, `sin`, rotação `Q`/`K`) | `FP32` | **`FP32` obrigatório** | Cálculo e aplicação rotativa em `float32`, retornando ao dtype da atenção antes do `SDPA` (`REV7.1`). |
| Projeções lineares (`W_q`, `W_k`, `W_v`, `W_o`, `W_gate`, `W_up`, `W_down`) e `SDPA` | `FP32` | `FP16` sob `torch.amp.autocast("cuda", dtype=torch.float16)` | Aproveita Tensor Cores FP16 da T4 (`sm_75`). **Proibido assumir `BF16` ou `FlashAttention-2`.** |
| Ativação `SwiGLU` (`SiLU(gate) * up`) | `FP32` | `FP16` (ou `FP32` se observado overflow em `EXP-N6a`, documentado) | Operação elementwise excluída de `N_matmul_total` (`REC-01`). |
| Cabeça `LM Head` (`W_lm = W_emb^T`) e `logits` | `FP32` | **`FP32` obrigatório** | Executada sob `autocast(enabled=False)` em `float32` (`REV7.1`). |
| `Cross-Entropy Loss` | `FP32` | **`FP32` obrigatório** | `F.cross_entropy(logits_fp32.reshape(-1, V), targets.reshape(-1))` em `float32`. |
| `GradScaler` | Desabilitado | `GradScaler("cuda", init_scale=65536.0, growth_factor=2.0, backoff_factor=0.5, growth_interval=2000)` | **Sem piso arbitrário de `grad_scale`** (`REV7.1` / `D-011`). |

---

## 3. Tokenizadores de M2-A e Gerador Determinístico de Lotes Sintéticos (Requisitos Complementares 1–4)

### 3.1 Variante `A-Nano-Byte` (`V = 260`): Tokens Especiais e Política UTF-8

Para eliminar qualquer ambiguidade de codificação (Requisito Complementar 1 e 2 — `PROPOSTA EXPERIMENTAL M2-A.1`):

| Token ID | Símbolo | Papel Formal |
| :---: | :--- | :--- |
| `0` | `<PAD>` | Preenchimento opcional (nunca emitido a partir de bytes UTF-8 válidos; ignorável em perda quando explicitamente configurado). |
| `1` | `<BOS>` | Início explícito de sequência (opcional em `encode(..., add_bos=True)`). |
| `2` | `<EOS>` | Fim explícito de sequência (opcional em `encode(..., add_eos=True)`). |
| `3` | `<UNK>` | Sentinela reservada de diagnóstico (nunca necessária para bytes UTF-8 válidos, que cobrem integralmente `0x00..0xFF`). |
| `4 .. 259` | Bytes brutos `0x00 .. 0xFF` | Bijeção exata `token_id = byte_value + 4` e `byte_value = token_id - 4` (`256` valores). |

**Total exato do vocabulário:** `4 + 256 = 260 = V`.

**Política normativa de `encode` e `decode` (`ByteTokenizer`):**
- **`encode(text: str, add_bos: bool = False, add_eos: bool = False) -> list[int]`:**
  1. Codifica `raw = text.encode("utf-8", errors="strict")` (rejeita surrogates inválidos fail-closed sem normalização Unicode silenciosa, preservando os bytes exatos da string).
  2. Mapeia cada byte `b in raw` para `b + 4` (garantidamente em `4..259`).
  3. Opcionalmente prefixa `1` (`<BOS>`) e/ou sufixa `2` (`<EOS>`).
- **`decode(ids: Sequence[int], skip_special_tokens: bool = True, errors: Literal["strict", "replace"] = "replace") -> str`:**
  1. Valida cada `tid in ids`: qualquer valor fora de `[0, 259]` lança `ValueError` (fail-closed).
  2. Se `skip_special_tokens=True`, remove IDs em `{0, 1, 2, 3}`; se `False`, substitui cada token especial pela sua representação textual explícita (`"<PAD>"`, `"<BOS>"`, `"<EOS>"`, `"<UNK>"`) mantendo segmentos de bytes contíguos decodificados corretamente.
  3. Converte cada ID de byte `tid >= 4` em `tid - 4` formando `bytes` e aplica `.decode("utf-8", errors=errors)`.
  4. O padrão `errors="replace"` (`U+FFFD`) suporta saídas geradas arbitrariamente que possam terminar no meio de um caractere multibyte UTF-8; o modo `errors="strict"` garante e testa a propriedade **roundtrip sem perda**: `decode(encode(s), errors="strict") == s` para toda string Unicode válida (incluindo acentos PT-BR, pontuação e emojis multibyte).

### 3.2 Variante `A-Nano-Subword` (`V = 8192`): Vocabulário Sintético Sem Tokenizer Pré-Treinado

Para atender ao Requisito Complementar 3 sem violar o bloqueio de corpus real (`M3`) nem usar arquivos pré-treinados externos (`PROPOSTA EXPERIMENTAL M2-A.1`):
- `SyntheticSubwordTokenizer(vocab_size=8192)` implementa um vocabulário sintético determinístico fechado de tamanho exato `8192`:
  - IDs `0..3`: idênticos aos especiais (`0=<PAD>`, `1=<BOS>`, `2=<EOS>`, `3=<UNK>`).
  - IDs `4..8191` (`8188` símbolos): identificadores simbólicos determinísticos `"TOK_0004"` até `"TOK_8191"`, com `encode`/`decode` sobre sequências separadas por espaço exclusivamente para validação de contrato em `M2-A`.
- **Proibição explícita:** em `M2-A`, é estritamente proibido carregar tokenizadores pré-treinados (`tiktoken`, HuggingFace `AutoTokenizer`, modelos SentencePiece/BPE pré-existentes) ou treinar tokenizador sobre corpus real (o treinamento do tokenizador Subword PT-BR no `train` split licenciado pertence exclusivamente a `M3`).

### 3.3 Gerador Determinístico de Lotes Sintéticos (`SyntheticBatchGenerator`)

Para atender ao Requisito Complementar 4 e eliminar alvos sintéticos incompatíveis (`B02` — `PROPOSTA EXPERIMENTAL M2-A.1`):
- Todas as rotinas de geração executam exclusivamente em CPU utilizando instância dedicada `gen = torch.Generator(device="cpu").manual_seed(effective_seed)` (sem alterar o estado do PRNG global do PyTorch ou do Python), garantindo lotes **100% bit-a-bit idênticos** em Windows, Linux CPU e Google Colab T4.
- Cada lote bruto é gerado com comprimento `T + 1`, sendo fatiado de forma única e padronizada na fronteira do gerador em:
  - `input_ids = seq[:, :-1]` de shape `(B, T)`;
  - `targets = seq[:, 1:]` de shape `(B, T)`.
- Três geradores nomeados e imutáveis por experimento:
  1. **`uniform_non_special(B, T, V, data_seed)`** *(usado em `EXP-N1` e `EXP-N2` causal)*: amostra inteiros uniformes em `[4, V - 1]` de shape `(B, T + 1)`.
  2. **`prefix_unique_overfit(B=4, T=256, V, data_seed)`** *(usado em `EXP-N2` overfit sintético)*:
     - Define tokens iniciais **estritamente distintos** na posição `0`: `seq[i, 0] = 4 + i` para `i = 0, 1, 2, 3` (`4` prefixos disjuntos desde o primeiro token!);
     - Preenche `seq[:, 1:T + 1]` com inteiros amostrados deterministicamente em `[4, V - 1]`;
     - **Asserção matemática pré-treino obrigatória:** verifica programaticamente que `len(set(seq[i, 0].item() for i in range(B))) == B`, garantindo **`prefix_conflict_count == 0`** para todo comprimento de prefixo `1..T`! Consequentemente, o **piso teórico de Bayes do micro-lote é exatamente `0.0` nats** e a acurácia ótima teórica é **`100.0%`**, eliminando qualquer incompatibilidade estrutural de alvos.
  3. **`structured_markov_stream(step_idx, B, T, V, data_seed)`** *(usado em `EXP-N6a` e `EXP-N7`)*:
     - Semente determinística por passo: `step_seed = (data_seed + step_idx * 1000003) & 0x7FFFFFFF`;
     - Gera sequências sintéticas estruturadas (sem texto real!) combinando um núcleo recorrente de transições determinísticas (ex.: `75%` de probabilidade de transição para uma tabela fixa de sucessores `next_map[prev_tok]` sobre um subconjunto ativo estruturado de `[4, V - 1]` + `25%` de saltos determinísticos controlados em `[4, V - 1]`), produzindo um sinal estatístico realmente aprendível para que `EXP-N6a` avalie convergência paralela realista entre `FP32` e `FP16 AMP` ao longo de `200` passos.

---

## 4. Formalização da Causalidade Forward, Backward e Alinhamento de Alvos (Resolução `B03`)

### 4.1 Alinhamento Obrigatório `input_ids` vs `targets` (Prevenção de Vazamento do Alvo)

Dada uma sequência bruta `seq` de shape `(B, T + 1)` contendo tokens `(s_0, s_1, ..., s_T)`:
- **`input_ids = seq[:, :-1]`** contém `(s_0, s_1, ..., s_{T-1})`, shape `(B, T)`.
- **`targets = seq[:, 1:]`** contém `(s_1, s_2, ..., s_T)`, shape `(B, T)`.
- Na posição `t in {0, ..., T - 1}`, o vetor `logits[:, t, :]` deve ser função exclusiva de `(s_0, ..., s_t)` e prediz `targets[:, t] = s_{t+1}`.
- Como `s_{t+1}` entra no modelo em `input_ids[:, t + 1]` (estritamente à direita de `t`), o cumprimento da causalidade estrita bloqueia matematicamente qualquer acesso do modelo ao próprio alvo `targets[:, t]`.
- **Invariante de deslocamento único:** `ThothGPTModern.forward(input_ids, targets)` **não realiza deslocamento interno adicional** — avalia diretamente `F.cross_entropy(logits_fp32.reshape(-1, V), targets.reshape(-1))` esperando pares já alinhados `(input_ids, targets)` de mesmo shape `(B, T)`. Um teste dedicado verifica que `targets` desalinhados (`targets == input_ids`) são rejeitados pelo contrato do gerador de lotes (`NC-3`).

### 4.2 Teste Causal Direto — Forward

- **Ambiente controlado de referência:** `FP32` puro (`autocast` desabilitado), `dropout = 0.0`, `model.eval()`, `torch.use_deterministic_algorithms(True)`, backend explícito (`MATH` em CPU; e validado separadamente em `MATH` e `EFFICIENT_ATTENTION` quando em GPU T4).
- **Entrada:** lote `x_a` de shape `(B = 2, T = 64)` gerado por `uniform_non_special` (`data_seed = 20260712`).
- **Posições de corte obrigatórias:** `t in {0, 1, 32, 62}` (cobrindo o primeiro token, o segundo, o ponto médio e `T - 2`, onde resta exatamente 1 token futuro em `t + 1 = 63`).
- **Perturbação estritamente futura:** construir `x_b = x_a.clone()` preservando `x_b[:, :t + 1] == x_a[:, :t + 1]` e alterando **100% dos tokens posteriores a `t`** via `x_b[:, t + 1:] = ((x_a[:, t + 1:] - 4 + 17) % (V - 4)) + 4` (garantindo `x_b[:, t + 1:] != x_a[:, t + 1:]` em todas as posições).
- **Critérios normativos:**
  1. **Invariância causal exata:** `max_abs_diff = (logits_a[:, :t + 1, :] - logits_b[:, :t + 1, :]).abs().max().item() == 0.0` (exigência normativa exata preservada no ambiente controlado FP32).
  2. **Sanidade de não-degenerescência futura:** `(logits_a[:, t + 1:, :] - logits_b[:, t + 1:, :]).abs().max().item() > 0.0` (comprovando que os tokens futuros efetivamente propagam no modelo e não foram descartados ou zerados).

### 4.3 Teste Causal Direto — Backward sobre Ativações Individuais de Embedding

> **Regra obrigatória (`B03`):** **NUNCA utilizar o gradiente agregado da matriz `W_emb` (`model.tok_emb.weight.grad`) como evidência de causalidade.** Se um mesmo ID de token ocorrer simultaneamente em uma posição passada `p <= t` e em uma posição futura `q > t`, a matriz `W_emb.grad` agrega ambos os gradientes na mesma linha, produzindo falsos positivos ou mascarando vazamentos por posição.

**Procedimento formal obrigatório:**
1. Executar `model` em `FP32` puro, `dropout = 0.0`, `model.eval()` (com parâmetros habilitados ou via tensor de ativações com `requires_grad = True`), para cada posição de corte `t in {0, 1, 32, 62}` (`B = 2`, `T = 64`).
2. Capturar o tensor de **ativações individuais da camada de embedding** `h_emb` de shape `(B, T, d_model)` imediatamente após `tok_emb(input_ids)` e antes do Bloco `0` (via forward hook em `model.tok_emb` que chama `output.retain_grad()` ou suporte explícito `return_emb_activations` / `inputs_embeds` em modo de diagnóstico).
3. Fixar o alvo `target_t = targets[:, t]` (shape `(B,)`) e calcular a perda **exclusivamente na posição `t`**: `loss_t = F.cross_entropy(logits[:, t, :], target_t)` (e, como verificação complementar, sobre a soma escalar `logits[:, t, :].sum()`).
4. Executar `model.zero_grad(set_to_none=True)` e `loss_t.backward()`.
5. Inspecionar exclusivamente `grad_emb = h_emb.grad` (shape `(B, T, d_model)`):
   - **Zero exato no futuro:** `max_abs_grad_future = grad_emb[:, t + 1:, :].abs().max().item() == 0.0`;
   - **Não-degenerescência na posição `t`:** `grad_emb[:, t, :].abs().max().item() > 0.0` (comprovando grafo autograd íntegro conectado até `h_emb`).

### 4.4 Controles Negativos Obrigatórios (Auto-Validação do Detector Causal)

A suíte `test_causal_mask.py` **deve obrigatoriamente incluir três controles negativos** (usando fixtures isoladas apenas nos testes, nunca no código de produção) demonstrando que os detectores realmente capturam falhas:

| Controle Negativo | Falha Deliberadamente Injetada (Apenas em Teste) | Comportamento Obrigatório Esperado |
| :--- | :--- | :--- |
| **`NC-1` (Forward não causal)** | Wrapper de teste executando atenção com `is_causal = False` (sem máscara triangular superior). | O teste forward **DEVE falhar** detectando `max_abs_diff > 0.0` nas posições `0..t`. |
| **`NC-2` (Backward não causal)** | Mesmo wrapper não causal (`is_causal = False`) avaliado via `h_emb.retain_grad()` na posição `t`. | O teste backward **DEVE falhar** detectando `max_abs_grad_future > 0.0` nas ativações `t+1..T-1`. |
| **`NC-3` (Vazamento de alvo por alinhamento incorreto)** | Construtor de lote recebendo `targets == input_ids` (sem deslocamento `+1`) submetido ao validador de alinhamento do gerador. | O validador **DEVE rejeitar** o par desalinhado com erro explícito (fail-closed). |

---

## 5. Protocolos Experimentais e Critérios Quantitativos Pré-Registrados (Resolução `B02`)

> **Cláusula anti-ajuste retrospectivo (`B02`):** Todos os lotes sintéticos, sementes, geradores, hiperparâmetros e limiares quantitativos definidos nas tabelas abaixo são **pré-registrados antes da execução**. É estritamente proibido afrouxar ou alterar critérios retrospectivamente após observar resultados experimentais para transformar uma falha em aprovação. Qualquer revisão futura exigirá nova versão documental explícita com justificativa técnica e aprovação prévia.

### 5.1 Matriz Quantitativa de Aprovação (`EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7`)

| Protocolo | Variantes & Ambiente | Entrada Sintética & Hiperparâmetros Fixos | Critérios Quantitativos Obrigatórios de Aprovação (Todos `PROPOSTA EXPERIMENTAL M2-A.1` salvo onde indicado `NORMATIVO`) | Critério Objetivo de Falha |
| :--- | :--- | :--- | :--- | :--- |
| **`EXP-N1`** *(Init aleatória + Contagem exata)* | `A-Nano-Subword` e `A-Nano-Byte` (`CPU` e `GPU T4`) | `seed = 42`, `seed_alt = 1337`, `data_seed = 20260712`, `uniform_non_special(B=4, T=256)` (`1024` tokens avaliados em `FP32`, `eval()`, sem atualização). | 1. **`test_param_counts()` exato (`NORMATIVO`):** `13767552` (Subword) e `10721664` (Byte), `N_rmsnorm = 4992`, `N_other = 0`, `N_matmul_total = 13762560 / 10716672`, `tie_embeddings` verificado por `data_ptr()`.<br>2. **Zero pesos externos (`NORMATIVO`):** auditoria estática de imports proibidos aprovada.<br>3. **Tolerância da perda inicial `L0` frente a `ln(V)`:** `\|L0 - ln(V)\| <= 0.50` nats (`A-Nano-Subword`: `ln(8192) = 9.0109` -> `[8.5109, 9.5109]`; `A-Nano-Byte`: `ln(260) = 5.5607` -> `[5.0607, 6.0607]`) e `max_abs(logits) > 0.0`.<br>4. **Estatísticas de inicialização:** `RMSNorm.weight` identicamente `1.0` (`max_abs(gamma - 1.0) == 0.0`); `std(W_emb)` em `[0.018, 0.022]`; `std(W_o)` e `std(W_down)` em `[0.0045, 0.0072]` (centrado em `0.005774`).<br>5. **Divergência entre sementes:** `L2_dist(weights_seed42, weights_seed1337) > 1.0` nos pesos estocásticos; determinismo exato `L2_dist == 0.0` para duas instâncias com mesma `seed = 42`.<br>6. `0` `NaN`/`Inf` em pesos, logits e perda. | Qualquer divergência de 1 parâmetro, import proibido, `L0` fora da faixa, `gamma != 1.0`, `L2 == 0` entre seeds distintas ou `NaN`/`Inf`. |
| **`EXP-N2` (Parte A — Causal)** | `A-Nano-Subword` e `A-Nano-Byte` (`CPU` e `GPU T4`) | `FP32`, `dropout = 0.0`, `B = 2`, `T = 64`, `t in {0, 1, 32, 62}`, `uniform_non_special`, `data_seed = 20260712`. | 1. **Forward (`NORMATIVO`):** `max_abs_diff == 0.0` em `0..t` e `> 0.0` em `t+1..T-1`.<br>2. **Backward (`NORMATIVO`):** `h_emb.grad[:, t+1:, :].abs().max() == 0.0` e `h_emb.grad[:, t, :].abs().max() > 0.0`.<br>3. **Controles negativos:** `NC-1`, `NC-2` e `NC-3` detectam 100% das falhas deliberadas. | Qualquer vazamento `> 0.0`, degenerescência nula no presente/passado ou falha de detecção em `NC-1`/`NC-2`/`NC-3`. |
| **`EXP-N2` (Parte B — Overfit Sintético)** | `A-Nano-Subword` e `A-Nano-Byte` (`CPU` smoke + **`GPU T4` FP16 AMP obrigatório**) | `prefix_unique_overfit(B=4, T=256)` (`prefix_conflict_count == 0`, `1024` tokens/step), `seed = 42`, `data_seed = 20260712`, `lr = 1e-3` constante, `warmup = 0`, `dropout = 0.0`, `wd = 0.0`, `AdamW(0.9, 0.95, eps=1e-8)`, `clip = 1.0`. | 1. **Número máximo de passos:** `max_steps = 300` (parada antecipada opcional permitida apenas após satisfazer os critérios 2–4 por `5` passos consecutivos).<br>2. **Perda final máxima:** `final_loss <= 0.10` nats.<br>3. **Redução mínima de perda:** `final_loss <= 0.05 * L0` (redução `>= 95.0%` frente a `L0`).<br>4. **Acurácia mínima de predição de próximo token:** `next_token_accuracy >= 99.0%` (`>= 1014 / 1024` tokens corretos via `argmax(logits, dim=-1) == targets`).<br>5. **Saúde dos gradientes:** gradientes finitos (`0 NaN/Inf`) e estritamente `> 0.0` em 100% dos grupos treináveis durante a fase ativa (passo `0` e passo `10`). | Não atingir `final_loss <= 0.10` ou `accuracy >= 99.0%` em `300` passos, camada com gradiente morto ou qualquer `NaN`/`Inf`. |
| **`EXP-N6a`** *(Estabilidade `FP16 AMP` vs `FP32`)* | `A-Nano-Subword` e `A-Nano-Byte` (**`GPU T4` obrigatório**) | `200` passos (`steps 0..199`), `structured_markov_stream(B=4, T=256, data_seed=20260712)`, `seed = 42` idêntica para ambos os ramos, `lr_pico = 3e-4`, warmup `20` passos + cosseno até `3e-5`, `dropout = 0.0`, `wd = 0.1` (sem 1D/emb), `AdamW(0.9, 0.95, eps=1e-8)`, `clip = 1.0`. | 1. **Zero `NaN`/`Inf` persistentes (`NORMATIVO`):** `0` `NaN`/`Inf` nos pesos em todos os `200` passos; `0` perdas `NaN`/`Inf`; `0` `grad_norm` `NaN`/`Inf` nos passos não pulados.<br>2. **Atualizações efetivas mínimas:** `effective_optimizer_steps >= 180` de `200` (`>= 90.0%`; `skipped_steps <= 20`).<br>3. **Tratamento de *skipped steps* (`GradScaler`):** `max_consecutive_skipped_steps <= 5`; **sem piso artificial de `grad_scale`** (`NORMATIVO`); registro completo de `grad_scale`, `skipped`, `grad_norm_pre_clip`, `loss_fp16`, `loss_fp32` passo a passo.<br>4. **Tolerância `FP16` vs `FP32`:** passo `0` `\|loss_fp16(0) - loss_fp32(0)\| <= 1e-2` nats; média dos últimos `20` passos (`180..199`): diferença relativa `<= 5.0%` (`\|m16 - m32\| / max(m32, 1e-6) <= 0.05`) **E** diferença absoluta `<= 0.15` nats; nenhum passo `k >= 20` com `loss_fp16(k) - loss_fp32(k) > 0.50` nats.<br>5. **Convergência líquida:** ambos os ramos reduzem a perda média final em pelo menos `0.10` nats frente ao passo `0`. | `NaN`/`Inf` em pesos, `effective_optimizer_steps < 180`, `> 5` skipped steps consecutivos, divergência `FP16 vs FP32` acima das tolerâncias ou estagnação total. |
| **`EXP-N7`** *(Profiling T4 + CPU + `SDPA` + RAM + `MFU`)* | `A-Nano-Subword` e `A-Nano-Byte` (**`GPU T4` obrigatório** + linha de base `CPU`) | T4: `structured_markov_stream`, `B_micro = 8`, `G_acc = 4` (`B_eff = 32`), `T = 512`, `warmup = 20`, `measure_steps_1 = 100` (2 repetições) + `measure_steps_2 = 300`; CPU smoke: `B_eff = 2`, `T = 128`, `warmup = 2`, `measure = 10`. | 1. **SDPA sem fallback silencioso (`NORMATIVO`):** teste forçado `EFFICIENT_ATTENTION` vs `MATH` via `sdpa_kernel([backend])`; equivalência numérica `FP32 <= 1e-4` (logits) / `<= 1e-5` (loss) e `FP16 AMP <= 2e-2` (logits) / `<= 5e-3` (loss) quando ambos disponíveis.<br>2. **RAM conservadora (`NORMATIVO`):** `0 OOM`, `ram_delta_peak_gb <= ram_available_start_gb - reserve_gb` **E** `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`.<br>3. **Reconciliação `MFU_approx` (`NORMATIVO`):** `N_total == N_matmul_total + N_rmsnorm + N_other` + fórmula oficial `FLOPs_step_total` (`6x`) + registro do backend efetivo.<br>4. **Tolerância de repetição do profiling:** `\|median_ms_run2 - median_ms_run1\| / median_ms_run1 <= 0.15` (`<= 15%`) e `\|median_ms_dur2 - median_ms_dur1\| / median_ms_dur1 <= 0.15` (ressalvado throttling térmico da T4 comprovado por log de clock/temperatura `nvidia-smi`). | OOM em VRAM ou RAM, violação de qualquer desigualdade de RAM, fallback silencioso de `SDPA`, erro na reconciliação de `N_matmul_total` ou divergência inexplicada `> 15%`. |

---

## 6. Instrumentação de Hardware: CPU e Google Colab GPU NVIDIA T4 `sm_75` (Resolução `B04`)

### 6.1 Procedimento de Verificação e Fixação de Dependências (Exclusivamente Documental Agora)

> **Restrição cumprida:** Nesta missão documental `M2-A.1`, **nenhuma dependência foi instalada**. O procedimento abaixo define exatamente o protocolo obrigatório a ser executado no início da futura implementação de `M2-A`.

1. **Perfil Local CPU (Linux x86_64 / Windows):**
   - Criar ambiente virtual isolado mantendo intactos os ambientes e lockfiles de `M1.2` (`requirements-m1-2*.lock`).
   - Verificar `Python >= 3.11` (alvo de referência Linux `3.12` / `3.13`).
   - Instalar versões compatíveis fixadas de `torch` (wheel CPU), `psutil` e `safetensors`, registrando imediatamente versões exatas e hashes SHA-256 em `requirements-m2a-cpu.lock`.
   - Executar checagem de APIs obrigatórias: presença de `torch.nn.attention.sdpa_kernel`, `SDPBackend`, `torch.amp.autocast`, `torch.amp.GradScaler`, `psutil.virtual_memory` e `safetensors.torch`.
2. **Perfil Google Colab GPU NVIDIA T4 (`sm_75`):**
   - **NÃO sobrescrever cegamente o binário CUDA do `torch` pré-instalado no Colab** sem antes validar compatibilidade com o driver NVIDIA da instância.
   - Executar script de sonda pré-experimento (`env_probe`) que registra e valida obrigatoriamente:
     - `python_version`, `platform`, `torch.__version__`, `torch.version.cuda`, `torch.backends.cudnn.version()`, saída bruta de `nvidia-smi` (driver, GPU, memória total, temperatura e clock);
     - `torch.cuda.is_available() == True`;
     - `torch.cuda.get_device_capability(0) == (7, 5)` (confirmação explícita da arquitetura Turing **`sm_75`**) e nome da GPU (`Tesla T4`);
     - Checagem explícita de não-presunção: registrar `bf16_native_supported` e `flash_attention_2_supported` (esperado **`false`** na T4 `sm_75`, proibindo assumir ambos!).
   - Instalar apenas o pacote local `thoth` + eventuais pacotes leves ausentes (`psutil`, `safetensors`), congelando o inventário real do runtime Colab (`pip freeze`) no artefato `colab_env_freeze.txt` do pacote de evidências `M2-A`.

### 6.2 Instrumentação de Tempo, RAM Global vs RAM de Processo, VRAM e `MFU_approx`

#### Unidades Consistentes
Todas as métricas de memória (RAM global, RAM do processo e VRAM da GPU) devem ser calculadas e registradas **estritamente em `GiB` (`bytes / 1024^3`)**. Para compatibilidade direta com os nomes de campo consagrados na `REV7.1` (`ram_total_gb`, `ram_available_start_gb`, `reserve_gb`, `ram_delta_peak_gb`, `ram_used_peak_gb`), todo arquivo JSON de saída de `EXP-N7` deve declarar explicitamente `"memory_unit": "GiB (1024^3 bytes)"`, impedindo mistura entre base binária (`GiB`) e base decimal (`GB = 10^9`).

#### Distinção Obrigatória: Memória Global do Ambiente vs Memória do Processo
1. **Memória global do ambiente (`psutil.virtual_memory()` — usada nas desigualdades normativas `REV7.1`):**
   - `ram_total_gb = vm.total / (1024 ** 3)`
   - `ram_available_start_gb = vm.available / (1024 ** 3)` *(medida imediatamente antes da alocação do modelo e lotes)*
   - `ram_used_start_gb = (vm.total - vm.available) / (1024 ** 3)` *(definição consistente `total - available`, eliminando divergências de cache/buffers entre kernels Linux)*
   - `ram_used_peak_gb = max_t((vm_t.total - vm_t.available) / (1024 ** 3))`
   - `ram_delta_peak_gb = max(0.0, ram_used_peak_gb - ram_used_start_gb)`
   - **Desigualdades normativas preservadas (`REV7.1` `M3-R4`):**
     - `reserve_gb = max(1.5, 0.15 * ram_total_gb)`
     - Pré-checagem: se `ram_available_start_gb <= reserve_gb` -> abortar antes do treino com `RUNTIME_INSUFFICIENT_FREE_RAM`;
     - Teto 1: `ram_delta_peak_gb <= (ram_available_start_gb - reserve_gb)`;
     - Teto 2: `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`.
2. **Memória do processo Python/PyTorch (`psutil.Process(os.getpid()).memory_info().rss` — diagnóstica, registrada separadamente):**
   - `proc_rss_start_gb`, `proc_rss_peak_gb` e `proc_rss_delta_peak_gb`, permitindo atribuir claramente crescimento de memória do processo versus atividade externa do SO/Colab.
3. **Frequência de amostragem de RAM:**
   - Amostragem síncrona na linha de base pré-alocação, pós-inicialização do modelo/otimizador e ao final de **cada passo** (`warmup` e `measure`), somada a uma thread daemon leve de amostragem a **`250 ms` (`4 Hz`)** durante a janela de medição para capturar picos transientes intra-passo.
4. **Métricas de VRAM na GPU T4:**
   - Resetar estatísticas com `torch.cuda.reset_peak_memory_stats(0)` ao final do aquecimento (registrando também o pico global desde o início da corrida);
   - Registrar `vram_total_gb`, **`vram_allocated_peak_gb`** (`torch.cuda.max_memory_allocated(0) / 1024**3`) e **`vram_reserved_peak_gb`** (`torch.cuda.max_memory_reserved(0) / 1024**3`).

#### Cronometragem, Throughput e Fórmula Oficial de `MFU_approx`
- **Passos de aquecimento e medição (`T4`):** `warmup_profile_steps = 20` (excluídos da estatística); duração 1: `measure_steps_1 = 100` (2 repetições); duração 2: `measure_steps_2 = 300`.
- **Sincronização CUDA obrigatória:** antes do início de cada passo medido (`t0`) e imediatamente após a conclusão de `scaler.update()` / `optimizer.step()` (`t1`), executar obrigatoriamente `torch.cuda.synchronize(0)` para medição de parede via `time.perf_counter()` (capturando tempo real ponta a ponta com overhead de host), acompanhada opcionalmente de `torch.cuda.Event(enable_timing=True)` para o tempo estrito em GPU.
- **Métricas por passo efetivo (`B_eff = B_micro * G_acc`):**
  - `ms_per_step = step_time_seconds * 1000.0` (reportando `mean`, `median/p50`, `p90`, `p95`, `min`, `max`);
  - `tokens_per_sec = (B_eff * T) / step_time_seconds` (reportando média harmônica global `(measure_steps * B_eff * T) / total_wall_time_seconds` e mediana por passo).
- **Fórmula oficial preservada (`REV7.1` `M1-R5`, `REC-01`):**
  - `FLOPs_step_total = 6 * N_matmul_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff`
  - `MFU_approx = (FLOPs_step_total / step_time_seconds) / (Peak_TFLOPS_ref * 1e12)`
  - `Peak_TFLOPS_ref = 65.0` (`FP16 AMP` Tensor Cores na T4) ou `8.1` (`FP32` na T4).
- **Valores analíticos de referência do numerador (para testes unitários `test_ram_and_mfu_formula.py` com `B_eff = 32, T = 512`, SEM presumir tempo nem MFU):**
  - `A-Nano-Subword` (`N_matmul_total = 13.762.560`): `FLOPs_linear = 1.352.914.698.240`, `FLOPs_attn_6x = 115.964.116.992`, `FLOPs_step_total = 1.468.878.815.232` FLOPs (`1,468879 TFLOPs/step` úteis).
  - `A-Nano-Byte` (`N_matmul_total = 10.716.672`): `FLOPs_linear = 1.053.491.724.288`, `FLOPs_attn_6x = 115.964.116.992`, `FLOPs_step_total = 1.169.455.841.280` FLOPs (`1,169456 TFLOPs/step` úteis).
- **Registro separado de FLOPs úteis vs características do backend efetivo (`REC-01`):** o relatório JSON de `EXP-N7` registra em campos distintos:
  - `useful_causal_flops_step` (convenção causal útil `6x` acima, usada no cálculo de `MFU_approx` para comparabilidade direta);
  - `sdpa_backend_executed` (`"EFFICIENT_ATTENTION"` ou `"MATH"`);
  - `backend_attention_work_note` (`"~7x with backward recomputation"` para `EFFICIENT_ATTENTION` vs `"12x dense upper+lower triangle"` para `MATH`);
  - `excluded_non_matmul_ops` (`["RMSNorm", "RoPE", "SwiGLU_SiLU_mul", "softmax", "cross_entropy_logsumexp", "AdamW", "memory_copies"]`).

### 6.3 Procedimento de Teste Forçado de `SDPA` (Ausência Absoluta de Fallback Silencioso)

Em toda execução de `test_sdpa.py` e `EXP-N7` na T4:
1. Executar o bloco de atenção **exclusivamente** sob gerenciador restritivo de backend único:
   - Teste 1: `with torch.nn.attention.sdpa_kernel([SDPBackend.EFFICIENT_ATTENTION]): ...`
   - Teste 2: `with torch.nn.attention.sdpa_kernel([SDPBackend.MATH]): ...`
2. Como a lista contém **exatamente 1 backend permitido**, o PyTorch é tecnicamente impedido de fazer fallback silencioso para outro kernel: se o backend for incompatível com a GPU/dtype/shape, o PyTorch levanta `RuntimeError`.
3. Comparar:
   - **Disponibilidade efetiva:** `efficient_available: bool`, `math_available: bool`;
   - **Tolerância numérica (quando ambos disponíveis, mesmo modelo `seed = 42`, `dropout = 0.0`):** `FP32` `max_abs_diff(logits) <= 1e-4` e `max_abs_diff(loss) <= 1e-5`; `FP16 AMP` `max_abs_diff(logits) <= 2e-2` e `max_abs_diff(loss) <= 5e-3`;
   - **Comparação de desempenho:** `ms/step`, `tokens/s`, `vram_allocated_peak_gb`, `vram_reserved_peak_gb` e `MFU_approx` registrados lado a lado para cada backend disponível.
4. **Protocolo obrigatório de indisponibilidade:** caso `EFFICIENT_ATTENTION` lance `RuntimeError` na T4 do Colab:
   - Registrar integralmente a exceção, `torch.__version__`, `torch.version.cuda` e a disponibilidade (`efficient_available = false`);
   - Executar o profiling completo com `MATH` (registrado explicitamente como `"MATH"`);
   - **NÃO mascarar a indisponibilidade**, **NÃO declarar `EFFICIENT_ATTENTION` como validado**, e encaminhar o diagnóstico objetivo ao responsável do projeto para deliberação técnica.

---

## 7. Segurança, Licenças, Serialização `safetensors` e Preservação de `M1.2` (Requisitos Complementares 5–9)

### 7.1 Auditoria de Licenças Diretas e Transitivas (Requisito Complementar 5)

Em conformidade com `D-019` (THOTH.ai privado e proprietário):
- Dependências diretas previstas em `[project.optional-dependencies] neural`:
  - `torch` (`BSD-3-Clause`);
  - `psutil` (`BSD-3-Clause`);
  - `safetensors` (`Apache-2.0`).
- **Auditoria obrigatória de dependências transitivas na Etapa A/C:** ao criar o ambiente de `M2-A`, gerar automaticamente o relatório `THIRD_PARTY_LICENSES_M2A.md` inspecionando **100% dos pacotes diretos e transitivos instalados** (via `importlib.metadata` — ex.: `numpy`, `sympy`, `filelock`, `jinja2`, `networkx`, `fsspec`, `typing-extensions` e bibliotecas CUDA redistribuíveis no Colab), comprovando **zero dependências `GPL`/`AGPL` ou incompatíveis com `D-019`** e preservando intacto o arquivo `THIRD_PARTY_LICENSES.md` de `M1.2`.
- **Dependências proibidas:** `transformers`, `diffusers`, `accelerate`, `huggingface_hub` para carregamento de pesos, SDKs comerciais de LLM como núcleo (`openai`, `anthropic`, `google-genai`, etc.).

### 7.2 Serialização Segura em `safetensors`, Embeddings Compartilhados e Salvamento Atômico (Requisitos Complementares 6–7)

Para eliminar riscos de desserialização `pickle` e cumprir `D-021`:
1. **Formato de pesos:** exclusivamente **`.safetensors`** (`safetensors.torch.save_file` / `safetensors.torch.load_file`), sem uso de `pickle` em artefatos persistidos.
2. **Tratamento explícito de `tie_embeddings = true` em `safetensors`:** como `safetensors` rejeita tensores com armazenamento de memória compartilhado (`RuntimeError: Some tensors share memory`), `checkpoint_io.py` **deve**:
   - Na gravação: construir o dicionário canônico sem o alias redundante (`lm_head.weight`), salvando `tok_emb.weight` **uma única vez** no arquivo `.safetensors` e declarando `"tied_weights": {"lm_head.weight": "tok_emb.weight"}` no arquivo de metadados JSON;
   - Na restauração: carregar os tensores em CPU via `safetensors.torch.load_file`, validar nomes/shapes/dtypes exatos, carregar `state_dict` (com re-vinculação explícita `model.lm_head.weight = model.tok_emb.weight`) e asserir `model.lm_head.weight.data_ptr() == model.tok_emb.weight.data_ptr()` e ausência de `NaN`/`Inf`.
3. **Metadados seguros e manifesto SHA-256:** acompanhar cada `.safetensors` de `checkpoint_meta.json` (JSON estrito sem código executável contendo `package_version`, `model_config`, `param_audit`, `step`, `seed`, `data_seed`, `tied_weights`, `weights_sha256`, `created_utc`) e `checkpoint_manifest.sha256` listando os hashes SHA-256 de ambos os arquivos.
4. **Procedimento de salvamento atômico e restauração (`D-021`):**
   - **Escrita:** gravar `model.safetensors.tmp.<pid>.<uuid>` -> `flush()` + `os.fsync()` -> calcular SHA-256 -> `os.replace()` para `model.safetensors` -> gravar `checkpoint_meta.json.tmp` -> `fsync()` -> `os.replace()` -> `fsync` do diretório pai (em POSIX/Linux).
   - **Restauração fail-closed:** recalcular SHA-256 do `.safetensors` e do JSON antes de carregar; qualquer divergência de **1 único byte** dispara `CheckpointIntegrityError` e impede o carregamento. Testado explicitamente em `test_synthetic_overfit.py` (teste de roundtrip + teste de adulteração de 1 byte + teste de igualdade bit-a-bit dos logits pré-save vs pós-load em CPU FP32).

### 7.3 Fronteiras de Segurança e Preservação Integral de `M1.2` (Requisito Complementar 9)

- **`INV-01`:** `test_init_audit.py` verifica estaticamente que `02_NEURAL_MODEL/src/thoth_neural/` e `06_TRAINING/scripts/` não importam bibliotecas de modelos pré-treinados nem SDKs de APIs externas de IA.
- **`INV-02`:** teste estrutural de imports garante acoplamento **estritamente zero** de `thoth_neural` para `thoth_memory`, `SQLite`, `SEMANTIC`, `EPISODIC` ou `PROCEDURAL` (`write_autonomy_enabled = false` inalterado).
- **Preservação de `M1.2`:** todos os **5 schemas JSON `0.7.0-draft`** (`09_INTEGRATION_RUNTIME/schemas/v0.7.0/`), os módulos `thoth_memory` e `thoth_runtime` e os **104 testes automatizados de `M1.2`** permanecem **100% intactos**. O wheel padrão gerado em `M2-A` deve continuar instalável e funcional fora do checkout (`103 passed, 1 skipped`) **sem exigir `torch` instalado** (isolamento estrito em `[project.optional-dependencies] neural`).

---

## 8. Separação Formal: Aceite Técnico de M2-A vs Viabilidade de M3 (Resolução `B05`)

Fica estabelecida uma separação rígida entre dois portões de decisão independentes:

| Dimensão | Portão 1 — **Aceite Técnico de `M2-A`** | Portão 2 — **Decisão de Viabilidade e Autorização de `M3`** |
| :--- | :--- | :--- |
| **Natureza da decisão** | Engenharia e verificação experimental em dados 100% sintéticos. | Governança de recursos, dados, licenças, privacidade e alocação de treino real (`1M`–`5M` tokens). |
| **Critérios decisórios** | 1. Arquitetura `Thoth-GPT-Modern` implementada conforme `B01`;<br>2. Contagem paramétrica exata (`13767552` e `10721664`) e `tie_embeddings` comprovados (`EXP-N1`);<br>3. Causalidade forward + backward (`h_emb.retain_grad()`) e controles negativos `NC-1`/`NC-2`/`NC-3` aprovados (`EXP-N2`);<br>4. Overfit sintético atingindo todos os limiares quantitativos (`EXP-N2`);<br>5. Estabilidade numérica `FP16 AMP` vs `FP32` em `200` passos aprovada (`EXP-N6a`);<br>6. Profiling real CPU + T4 executado sem OOM, sem violação de RAM, sem fallback silencioso de `SDPA` e com reconciliação `MFU_approx` (`EXP-N7`);<br>7. Regressão integral `104/104` de `M1.2` verde e auditoria independente aprovada. | 1. Análise objetiva dos **resultados reais medidos** em `EXP-N7` (`tokens/s`, `ms/step`, `MFU_approx`, `vram_allocated_peak_gb`, `ram_used_peak_gb`, backend `SDPA` efetivo);<br>2. Estimativa real de orçamento computacional (horas de T4) derivada exclusivamente dos dados medidos;<br>3. Análise de custo estimado e disponibilidade prática de sessões/hardware;<br>4. **Aprovação humana expressa do responsável do THOTH.ai**;<br>5. **Gate jurídico e de privacidade conjunto (`D-008 + D-019 + D-020`):** manifesto concreto de corpus aprovado com licenças auditadas por item e protocolo LGPD aprovado. |
| **Velocidade mínima arbitrária** | **PROIBIDA:** não se impõe um piso arbitrário de `tokens/s` ou `MFU` para aprovar `M2-A`. | Avaliada empiricamente a posteriori sobre números reais medidos, nunca inventados antes da medição. |
| **Efeito de aprovação** | Encerra tecnicamente `M2-A`. **NÃO concede autorização automática para `M3`, `M2-B`, `A-Small` ou download de corpus.** | Somente uma deliberação formal separada do responsável libera o início de `M3`. |

---

## 9. Estratégia Única de Versionamento, Preservação de Baselines e Classificação de Execução (Requisitos Complementares 8 e 10)

### 9.1 Estratégia Única de Versionamento Técnico para M2-A

Para eliminar qualquer ambiguidade de versionamento deixada aberta em `v0.1-draft`:
- **Versão técnica única recomendada para `M2-A`:** **`0.7.0.dev4`** (em `pyproject.toml`, dando continuidade linear direta a `M1` `0.7.0.dev1` -> `M1.1` `0.7.0.dev2` -> `M1.2` `0.7.0.dev3`).
- **Versão contratual preservada:** **`0.7.0-draft`** (**inalterada e sem congelamento automático**; os cinco schemas de `M1` não são modificados em `M2-A`, mantendo a prerrogativa exclusiva do responsável para eventual congelamento futuro em `0.7.0`).
- **Empacotamento e lição aprendida `O-01`:** o artefato canônico distribuído (`thoth_ai_m1-0.7.0.dev4-py3-none-any.whl`, ou pacote derivado do workspace isolado `_M2A_WORKSPACE/`) será construído em ambiente Linux de referência e registrado de forma unívoca no manifesto SHA-256, segregado em arquivo de log próprio de quaisquer compilações locais auxiliares em Windows.

### 9.2 Preservação Integral de Baselines

Na futura execução de `M2-A`, o desenvolvimento ocorrerá em workspace isolado **`_M2A_WORKSPACE/`** inicializado exclusivamente a partir do ZIP canônico verificado de `M1.2` (`D686280DA3414EC3B6EB5DBF52363CC4947E7325CB0880C291412DA02E4DDEC1`), mantendo **100% imutáveis**:
- `00_FOUNDATION/`, `01_RESEARCH/` (incluindo Adendo Formal `1BC0317D...`), `REV1`–`REV7.1`;
- `_M1_WORKSPACE/`, `_M1_1_WORKSPACE/`, `_M1_2_WORKSPACE/`;
- `07_EXPERIMENTS/M1_EVIDENCE_PACK_v0.7.0-draft/`, `M1_1_EVIDENCE_PACK_v0.7.0-draft/` e `M1_2_EVIDENCE_PACK_v0.7.0-draft/`;
- `11_DOCUMENTATION/THOTH_M1_TECHNICAL_CLOSURE_RECORD_v1.0.md` e `11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.1-draft.md`.

### 9.3 Classificação Explícita: Testes em CPU vs GPU Real vs Verificações Documentais (Requisito Complementar 10)

| Classe de Execução | Código | O Que Valida em `M2-A` | Pode Ser Substituída por Simulação/CPU? |
| :--- | :--- | :--- | :--- |
| **Testes Automatizados em CPU** | `CPU_AUTOMATED` | `104/104` regressões `M1.2`, wheel fora do checkout sem `torch`, `test_param_counts.py`, `test_init_audit.py`, `test_causal_mask.py` (`FP32` + `NC-1`/`NC-2`/`NC-3`), `test_tokenizer_and_batches.py`, `test_ram_and_mfu_formula.py`, `checkpoint_io.py` (`safetensors` atômico + 1-byte tamper), `EXP-N1` CPU, smoke overfit CPU e smoke `EXP-N7` CPU. | — *(execução nativa offline em Linux/Windows CPU)* |
| **Execução Experimental em GPU Real (Colab T4 `sm_75`)** | `GPU_T4_REAL` | `env_probe` (`sm_75`), `EXP-N1` GPU, `EXP-N2` causal GPU + **overfit sintético `FP16 AMP`**, **`EXP-N6a`** (`200` passos `FP16 AMP` vs `FP32`), **`EXP-N7`** (teste forçado `EFFICIENT_ATTENTION` vs `MATH`, `100` + `300` passos + repetição, `vram_allocated/reserved`, RAM conservadora `psutil` e `MFU_approx`). | **NÃO.** Exige execução real em GPU NVIDIA T4 `sm_75` com logs brutos capturados. |
| **Verificações Exclusivamente Documentais / Governança** | `DOCUMENTARY_ONLY` | Revisão de aderência à `REV7.1` e `ATA_M0`, auditoria de licenças `THIRD_PARTY_LICENSES_M2A.md`, preservação de `0.7.0-draft`, separação de portões `M2-A` vs `M3`, conferência de manifestos SHA-256 e bloqueio de corpus real/releases. | — *(conferida por inspeção documental e auditoria independente)* |

---

## 10. Planejamento da Futura Implementação em Quatro Etapas e Matriz de Rastreabilidade

> **Aviso explícito:** As quatro etapas abaixo estão **apenas planejadas** nesta missão documental `M2-A.1`. Nenhuma etapa foi iniciada.

### 10.1 Plano Estruturado em Quatro Etapas (`Etapas A–D`)

| Etapa | Escopo Técnico Planejado | Artefatos Esperados (Futuros) | Portão de Saída da Etapa |
| :--- | :--- | :--- | :--- |
| **Etapa A — Arquitetura Neural** | Implementar `02_NEURAL_MODEL/src/thoth_neural/`: `config.py` (`A-Nano-Subword` e `A-Nano-Byte`, `tie_embeddings=True` obrigatório), `layers.py` (`RMSNorm` FP32, `RoPE` FP32, `CausalSelfAttention` com controle explícito `SDPA`, `SwiGLU` sem viés), `model.py` (`ThothGPTModern`, init aleatória + escala residual `1/sqrt(2*L)` + `RMSNorm=1.0`, `parameter_audit()`), `tokenizer.py` (`ByteTokenizer` `V=260` + `SyntheticSubwordTokenizer` `V=8192`), `batches.py` (`SyntheticBatchGenerator` nos 3 modos) e `inference.py`. | Código puro em `_M2A_WORKSPACE/02_NEURAL_MODEL/src/thoth_neural/` + `pyproject.toml` (`0.7.0.dev4`, extra `[neural]`) + `requirements-m2a-cpu.lock`. | `test_param_counts.py` verde (`13767552` e `10721664`), `0` acoplamento a `thoth_memory`, `0` imports proibidos. |
| **Etapa B — Validação em CPU** | Implementar `02_NEURAL_MODEL/tests/` (`test_param_counts.py`, `test_init_audit.py`, `test_causal_mask.py` com `NC-1`/`NC-2`/`NC-3`, `test_sdpa.py`, `test_tokenizer_and_batches.py`, `test_synthetic_overfit.py`, `test_ram_and_mfu_formula.py`) e `06_TRAINING/scripts/` (`checkpoint_io.py`, `train.py`, `profile_t4.py`) + `06_TRAINING/configs/` (`exp_n1.yaml`, `exp_n2.yaml`, `exp_n6a.yaml`, `exp_n7.yaml`). Executar toda a camada `CPU_AUTOMATED` e regressão `M1.2`. | Logs brutos `pytest` Linux/Windows (`104` testes `M1.2` + todas as novas suítes `M2-A` CPU), teste atômico `safetensors` + 1-byte tamper, smoke CPU `EXP-N7`. | 100% testes `CPU_AUTOMATED` verdes; zero regressão em `M1.2`; zero `NaN`/`Inf`. |
| **Etapa C — Validação em Colab T4 (`sm_75`)** | Executar notebook/scripts em sessão real do Google Colab com GPU NVIDIA T4 (`sm_75`): sonda de ambiente (`env_probe` + `colab_env_freeze.txt`), `EXP-N1`, `EXP-N2` (causal GPU + overfit `FP16 AMP`), `EXP-N6a` (`200` passos `FP16 AMP` vs `FP32`) e `EXP-N7` (`EFFICIENT_ATTENTION` vs `MATH` forçados, `100` + `300` passos + repetição, `psutil` RAM global/processo, VRAM, `MFU_approx`). | Logs brutos da T4 (`exp_n1_t4.json`, `exp_n2_t4.json`, `exp_n6a_t4.jsonl`, `exp_n7_t4.json`, `nvidia_smi_log.txt`, `colab_env_freeze.txt`). | Todos os critérios quantitativos da Seção 5 cumpridos (ou interrupção documentada conforme Seção 11). |
| **Etapa D — Entrega e Auditoria** | Executar regressão final `104/104` de `M1.2`, construir wheel canônico `0.7.0.dev4` em Linux e testar fora do checkout **sem `torch`** (`103 passed, 1 skipped`), consolidar `THIRD_PARTY_LICENSES_M2A.md`, notebook Colab executável `.ipynb`, relatório experimental (separando Aceite `M2-A` de Viabilidade `M3`), ZIP, manifesto SHA-256 completo e preservação dos baselines. | Pacote `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/` pronto para auditoria independente pelo ChatGPT. | 100% paridade SHA-256, zero afirmações não comprovadas, aprovação na auditoria independente. |

### 10.2 Matriz Completa de Rastreabilidade (Requisitos x Experimentos x Testes x Camada)

| Origem / ID | Requisito Especificado | Protocolo Experimental | Suíte / Script Alvo | Camada | Critério Objetivo Verificável |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`B01`** | Variantes `A-Nano-Subword` (`13767552`) e `A-Nano-Byte` (`10721664`), separação `P_bloco_matmul`/`P_bloco_total`/`N_rmsnorm`/`N_non_emb`, `tie_embeddings=true`, hiperparâmetros e init aleatória vs `RMSNorm=1.0` | `EXP-N1` | `test_param_counts.py`, `test_init_audit.py` | `CPU_AUTOMATED` + `GPU_T4_REAL` | Contagens 100% exatas, `data_ptr` compartilhado, `gamma == 1.0`, `std` nas faixas, `\|L0 - ln(V)\| <= 0.50`, `L2 > 1.0` entre seeds. |
| **`B02`** | Limiares quantitativos pré-registrados (`L0`, overfit `<= 300` passos / `<= 0.10` / `>= 99%`, `EXP-N6a` `>= 180/200` / `<= 5%` / `<= 0.15` nats, repetição `EXP-N7 <= 15%`), lotes compatíveis, sem ajuste retrospectivo | `EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7` | `test_synthetic_overfit.py`, `train.py`, `profile_t4.py` | `CPU_AUTOMATED` + `GPU_T4_REAL` | 100% dos limiares numéricos da Seção 5.1 atendidos sem alteração pós-execução. |
| **`B03`** | Causalidade forward `FP32` (`max_abs_diff == 0.0`), backward sobre `h_emb.retain_grad()` (`== 0.0`, sem `W_emb.grad`), controles negativos `NC-1`/`NC-2`/`NC-3`, alinhamento `seq[:, :-1]` / `seq[:, 1:]` | `EXP-N2` (Parte A) | `test_causal_mask.py`, `test_tokenizer_and_batches.py` | `CPU_AUTOMATED` + `GPU_T4_REAL` | `max_abs_diff == 0.0`, `max_abs_grad_future == 0.0`, `NC-1`/`NC-2`/`NC-3` 100% detectados. |
| **`B04`** | Instrumentação CPU + Colab T4 `sm_75`, pinning de deps, `B_eff`, `warmup`/`measure`, sync CUDA, RAM global vs processo em `GiB`, VRAM alocada/reservada, fórmula oficial `FLOPs_step_total`/`MFU_approx`, `SDPA` forçado sem fallback | `EXP-N7` | `test_sdpa.py`, `test_ram_and_mfu_formula.py`, `profile_t4.py` | `CPU_AUTOMATED` + `GPU_T4_REAL` | `sm_75` confirmado, `0 OOM`, 2 desigualdades RAM cumpridas, `SDPA` explícito sem fallback, reconciliação paramétrica exata. |
| **`B05`** | Separação formal entre Aceite Técnico de `M2-A` e Decisão de Viabilidade/Autorização de `M3` | Todos (`EXP-N1..N7`) | Relatório experimental `M2-A` | `DOCUMENTARY_ONLY` | Nenhum piso arbitrário de velocidade em `M2-A`; nenhuma liberação automática de `M3`. |
| **`RC-01`, `RC-02`** | 4 tokens especiais Byte (`0..3`), `V = 260`, UTF-8 estrito/replace e roundtrip sem perda | Suporte a `EXP-N1..N7` | `test_tokenizer_and_batches.py` | `CPU_AUTOMATED` | `len == 260`, `decode(encode(s), errors="strict") == s`, IDs inválidos -> `ValueError`. |
| **`RC-03`, `RC-04`** | Vocabulário sintético Subword `V = 8192` sem tokenizer pré-treinado; gerador determinístico CPU (`prefix_conflict_count == 0`) | `EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7` | `test_tokenizer_and_batches.py` | `CPU_AUTOMATED` | Bit-a-bit idêntico para mesma `data_seed`; `prefix_conflict_count == 0` em `EXP-N2`; zero arquivos externos. |
| **`RC-05`** | Auditoria de licenças diretas e transitivas (`D-019`) | Governança `M2-A` | `THIRD_PARTY_LICENSES_M2A.md` | `DOCUMENTARY_ONLY` | 100% pacotes auditados; `0` licenças `GPL`/`AGPL`. |
| **`RC-06`, `RC-07`** | Formato `safetensors` com deduplicação `tie_embeddings`, metadados JSON seguros, SHA-256, escrita atômica e restauração fail-closed | Suporte `D-021` | `checkpoint_io.py`, `test_synthetic_overfit.py` | `CPU_AUTOMATED` | Roundtrip bit-a-bit OK, `data_ptr` re-vinculado, adulteração de 1 byte -> `CheckpointIntegrityError`. |
| **`RC-08`, `RC-09`, `RC-10`** | Versionamento único `0.7.0.dev4` (`0.7.0-draft` preservado), `104/104` testes `M1.2` + wheel sem `torch`, taxonomia `CPU`/`GPU`/`DOC` | Regressão `M1.2` + entrega | Suítes `04_MEMORY/tests`, `09_INTEGRATION_RUNTIME/tests`, smoke wheel | `CPU_AUTOMATED` + `DOCUMENTARY_ONLY` | `104/104` verdes, wheel fora do checkout sem `torch` (`103 passed, 1 skipped`), baselines intactos. |

---

## 11. Riscos, Critérios de Interrupção (Kill Switches) e Limitações Remanescentes

### 11.1 Critérios Objetivos de Interrupção (Stop-Go)

Qualquer gatilho abaixo **interrompe imediatamente a futura execução de `M2-A`** e exige registro de causa-raiz e deliberação do responsável:

| ID | Risco | Gatilho Objetivo de Interrupção | Contenção / Ação Obrigatória |
| :--- | :--- | :--- | :--- |
| **`R-M2A-01`** | Indisponibilidade ou fallback silencioso de `SDPA` na T4 (`sm_75`) | Qualquer fallback silencioso não detectado, ou falha de `EFFICIENT_ATTENTION` exigindo decisão sobre uso exclusivo de `MATH`. | Bloquear mascaramento; registrar erro exato e encaminhar ao responsável conforme Seção 6.3. |
| **`R-M2A-02`** | Violação de RAM host ou OOM de VRAM | Disparo de `RUNTIME_INSUFFICIENT_FREE_RAM`, qualquer OOM, ou violação das duas desigualdades normativas de RAM. | Abortar perfilamento; aplicar plano seguro (`B_micro = 4, G_acc = 8`) somente com novo registro limpo e reexecução integral. |
| **`R-M2A-03`** | Divergência ou colapso em `FP16 AMP` | `NaN`/`Inf` em pesos, `effective_optimizer_steps < 180`, `> 5` *skipped steps* consecutivos ou divergência além da tolerância da Seção 5.1. | Inspecionar promoção `FP32` em `RMSNorm`/`RoPE`/`LM Head`/`CE` e escala residual; nunca inserir piso artificial de `grad_scale`. |
| **`R-M2A-04`** | Vazamento causal ou falha de controle negativo | `max_abs_diff > 0.0`, `max_abs_grad_future > 0.0` ou falha de `NC-1`/`NC-2`/`NC-3`. | Bloqueio imediato antes de qualquer treino sintético (`EXP-N6a`/`EXP-N7`). |
| **`R-M2A-05`** | Regressão de `M1.2` ou violação de isolamento | Falha em qualquer dos `104` testes `M1.2`, import de `thoth_memory` por `thoth_neural` ou dependência obrigatória de `torch` no pacote base. | Reverter mudança ofensora imediatamente. |
| **`R-M2A-06`** | Desvio de escopo ou violação de `ATA_M0` | Qualquer download de corpus real, uso de peso externo, chamada a API externa de IA ou execução de `A-Small`. | Parada imediata por violação normativa (`D-003`, `D-008`, `D-009`, `D-019`, `D-020`). |
| **`R-M2A-07`** | Preempção de sessão Colab ou corrupção de artefato | Interrupção de sessão T4 deixando logs incompletos ou divergência de SHA-256. | Descartar corrida truncada; aceitar apenas execuções completas com manifesto SHA-256 íntegro. |

### 11.2 Limitações Remanescentes Explicitamente Declaradas

1. **Nenhum experimento executado ainda:** todas as metas numéricas propostas em `B01`–`B04` permanecem propostas experimentais pré-registradas até a execução efetiva de `M2-A`.
2. **Versões concretas de PyTorch/CUDA dependentes da imagem ativa do Colab:** por determinação de governança, nenhuma dependência foi instalada nesta missão documental; as versões exatas serão verificadas e fixadas no início das Etapas A e C conforme Seção 6.1.
3. **Disponibilidade de `EFFICIENT_ATTENTION` na T4 (`sm_75`):** sujeita à verificação empírica real no runtime do Google Colab durante a Etapa C (não presumida).
4. **Ausência de estimativa de velocidade, duração ou custo de `M3`:** deliberadamente omitida conforme `B05` e `D-011`, aguardando medições empíricas reais de `EXP-N7`.
5. **Validade restrita ao escopo sintético:** aprovação técnica de `M2-A` comprova correção estrutural, causalidade, estabilidade numérica e comportamento em hardware real sobre dados sintéticos, mas não demonstra qualidade linguística em PT-BR nem libera `M3`.
