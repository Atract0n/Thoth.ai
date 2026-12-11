# THOTH.ai — Especificação de Planejamento do Marco M2-A (Núcleo Neural Puro Sintético)

**Documento:** `THOTH_M2A_PLANNING_SPEC_v0.1-draft.md`  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.1-draft.md`  
**Data:** 07/12/2026  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Estado:** Rascunho de planejamento para revisão e aprovação do responsável (**implementação NÃO iniciada**)  
**Base normativa vinculante:** `ATA_M0` (`00_FOUNDATION/`), `REV7.1` (`_WORKCOPY_MISSAO_01_REV7.1/`), Adendo Formal (`01_RESEARCH/THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md`) e baseline aceito `M1.2` (`0.7.0.dev3` / `0.7.0-draft`)  

> **Escopo documental estrito:** Este documento estabelece exclusivamente o planejamento técnico e de governança do marco **M2-A**, recuperando os requisitos já aprovados na documentação oficial da `REV7.1` e na `ATA_M0` sem criar `REV8`, sem redesenhar a arquitetura, sem antecipar congelamento de contratos (`0.7.0-draft` mantido) e sem escrever código ou iniciar treinamento.

---

## 1. Objetivo Oficial de M2-A (conforme documentação arquitetural aprovada)

De acordo com `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md`, `THOTH_NEURAL_DESIGN_v0.7.md`, `THOTH_EXPERIMENT_PLAN_v0.7.md` e a `ATA_M0` (`D-003`, `D-007`, `D-009`, `D-010`, `D-011`, `D-018`, `D-021`, `D-022`), o objetivo oficial de **M2-A** é:

1. **Implementar o núcleo estatístico neural puro `Thoth-GPT-Modern`** nas duas variantes mínimas comparáveis da família `A-Nano` (`A-Nano-Subword` e `A-Nano-Byte`), dedicado **exclusivamente à modelagem de linguagem causal pura** (predição do próximo token), sem extração estruturada acoplada ao modelo neural (`D-007`, `D-017`).
2. **Garantir inicialização estritamente aleatória a partir do zero** sob semente registrada (`seed`), comprovada por auditoria automatizada de origem de pesos (`INV-01` / `D-003`), com **zero pesos pré-treinados externos** e **zero APIs externas de inteligência artificial** como núcleo.
3. **Executar a validação estrutural, numérica e de hardware exclusivamente sobre dados 100% sintéticos (ZERO corpus real)** por meio da verificação de contagem exata de parâmetros (`test_param_counts()`) e dos quatro protocolos experimentais obrigatórios de `M2-A`:
   - `EXP-N1` (inicialização aleatória e contagem paramétrica exata);
   - `EXP-N2` (teste direto de causalidade no forward/backward e sobreajuste de micro-lote sintético);
   - `EXP-N6a` (estabilidade numérica de `FP16 AMP + GradScaler` versus `FP32` puro em lotes sintéticos);
   - `EXP-N7` (perfilamento real em GPU NVIDIA T4 `sm_75` + linha de base em CPU, verificação forçada de backend `SDPA`, política conservadora dinâmica de RAM via `psutil` e cálculo auditável de `MFU_approx`).
4. **Medir viabilidade real sem presumi-la (`D-011`)**, fornecendo evidência empírica reprodutível antes de qualquer deliberação futura sobre liberação de corpus real (`M3`) ou escalonamento para `A-Small` (`M4`).

---

## 2. Escopo Funcional e Técnico

### 2.1 Arquitetura Neural Aprovada (`Thoth-GPT-Modern`)

Conforme `THOTH_NEURAL_DESIGN_v0.7.md` (§2–§4), o modelo `Thoth-GPT-Modern` é um Transformer Decoder-Only causal puro com a seguinte composição exata:

- **Token Embedding:** matriz `W_emb` de dimensão `(V, d_model)`, inicializada com `Normal(0, 0.02)`, compartilhada (tied weights) com a projeção de saída `W_lm = W_emb^T` (sem viés).
- **L Blocos Transformer Pre-Norm:** cada bloco `l = 1..L` contém:
  1. `RMSNorm` de atenção (parâmetro `gamma` de tamanho `d_model`, calculado em `FP32`);
  2. Atenção Multi-Cabeça Causal (`MHA`, `H = H_kv = 6` na família `A-Nano`): projeções lineares sem viés `W_q`, `W_k`, `W_v`, `W_o` de dimensão `(d_model, d_model)`, codificação posicional rotativa `RoPE` calculada em `FP32` (sem parâmetros treináveis adicionais) e atenção via `torch.nn.functional.scaled_dot_product_attention` (`SDPA`) com seleção/verificação explícita de backend;
  3. Conexão residual;
  4. `RMSNorm` de FFN (parâmetro `gamma` de tamanho `d_model`, calculado em `FP32`);
  5. Feed-Forward `SwiGLU`: três projeções lineares sem viés — `W_gate` `(d_model, d_ff)`, `W_up` `(d_model, d_ff)` e `W_down` `(d_ff, d_model)` — com ativação `SiLU(x W_gate) * (x W_up)` projetada por `W_down`;
  6. Conexão residual.
- **Cabeça de Linguagem Final:** `RMSNorm` final (parâmetro `gamma` de tamanho `d_model`, em `FP32`) seguida de projeção linear amarrada `W_lm = W_emb^T`, com **logits e perda Cross-Entropy obrigatoriamente computados em `FP32`**.
- **Inicialização e Escala Residual:** `Normal(0, 0.02)` nos pesos lineares e embeddings; escala residual `1 / sqrt(2 * L)` aplicada às projeções de saída `W_o` e `W_down` de cada bloco; escalas de `RMSNorm` inicializadas em `1.0`.
- **Otimizador e Precisão de Referência (`D-011`):** `AdamW` com `beta1 = 0.9`, `beta2 = 0.95`, `weight_decay = 0.1` (excluindo explicitamente parâmetros 1D — `RMSNorm` — e embeddings `W_emb`); treinamento misto em `FP16 AMP + GradScaler` na T4 (`sm_75`), com proibição explícita de assumir suporte nativo a `bfloat16` ou `FlashAttention-2` na arquitetura Turing (`sm_75`).

### 2.2 Especificações Analíticas da Família `A-Nano` (a confirmar por `test_param_counts()`)

> **Nota epistêmica (`ATA_M0` `D-009`):** Os números da tabela abaixo são as **metas analíticas da especificação `REV7.1`**, que só poderão ser declaradas comprovadas após execução real e verde de `test_param_counts()` em `M2-A`.

| Grandeza Arquitetural | `A-Nano-Subword` (alvo `M2-A`) | `A-Nano-Byte` (alvo `M2-A`) |
| :--- | ---: | ---: |
| `d_model` | `384` | `384` |
| Camadas `L` | `6` | `6` |
| Cabeças `H` / `H_kv` | `6` / `6` | `6` / `6` |
| Dimensão por cabeça `d_head` | `64` | `64` |
| Dimensão FFN SwiGLU `d_ff` | `1024` | `1024` |
| Vocabulário `V` | `8192` *(subword sintético em M2-A)* | `260` *(256 bytes UTF-8 + 4 especiais)* |
| Contexto nominal `T` | `512` *(perfilado também em `T=256` em `EXP-N2`)* | `512` *(comparação alinhada em bytes reservada a `EXP-N8`/`M4`)* |
| Parâmetros por bloco `P_bloco` | `1769472` (`4 * 384^2 + 3 * 384 * 1024` matmul + `2 * 384` RMSNorm = `1770240` com RMSNorm; conferir desdobramento abaixo) | Idêntico ao backbone (`1770240` por bloco com RMSNorm) |
| `N_emb` (tied `W_emb`) | `3145728` (`8192 * 384`) | `99840` (`260 * 384`) |
| `N_non_emb` (`L * P_bloco + d_model`) | `10621824` | `10621824` |
| **`N_total` (`N_emb + N_non_emb`)** | **`13767552`** | **`10721664`** |
| `N_rmsnorm` (`(2 * L + 1) * d_model`) | `4992` | `4992` |
| `N_other_non_matmul_trainable` | `0` | `0` |
| **`N_matmul_total` (`N_total - N_rmsnorm`)** | **`13762560`** | **`10716672`** |

**Reconciliação algébrica verificável em `M2-A`:**
- Por bloco: `4 * 384 * 384 = 589824` (MHA) + `3 * 384 * 1024 = 1179648` (SwiGLU) = `1769472` parâmetros de matmul; somando `2 * 384 = 768` (`RMSNorm`) obtém-se `1770240` por bloco.
- Para `L = 6` blocos + `RMSNorm` final (`384`): `6 * 1770240 + 384 = 10621824` (`N_non_emb`), dos quais `6 * 1769472 = 10616832` são matmul e `13 * 384 = 4992` são `RMSNorm`.
- Identidade obrigatória em `EXP-N7`: `N_total = N_matmul_total + N_rmsnorm + N_other_non_matmul_trainable`.

### 2.3 Mapa Planejado de Módulos de `M2-A`

Derivado diretamente de `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` (§3) e do pacote reservado já existente em `M1.2` (`02_NEURAL_MODEL/src/thoth_neural/__init__.py` com status atual `NOT_IMPLEMENTED_IN_M1_RESERVED_FOR_M2A`):

| Diretório / Módulo Planejado | Responsabilidade Exclusiva em `M2-A` | Restrição Explícita |
| :--- | :--- | :--- |
| `02_NEURAL_MODEL/src/thoth_neural/config.py` | Definição imutável/validada das configurações `A-Nano-Subword`, `A-Nano-Byte` e parâmetros de inicialização/reprodutibilidade. | Sem presets de `A-Small` habilitados para execução em `M2-A`. |
| `02_NEURAL_MODEL/src/thoth_neural/layers.py` | Implementação de `RMSNorm` (FP32), `RoPE` (FP32), `CausalSelfAttention` com controle explícito de backend `SDPA` e `SwiGLUFFN` sem viés. | Proibido fallback silencioso de `SDPA` sob `EXP-N7`; zero dependências de bibliotecas de modelos pré-treinados. |
| `02_NEURAL_MODEL/src/thoth_neural/model.py` | Montagem de `ThothGPTModern`, tied weights `W_lm = W_emb^T`, inicialização aleatória auditável (`seed` + escala residual), relatório exato de contagem de parâmetros (`matmul`, `rmsnorm`, `other`) e forward causal em `FP32` logits. | Zero acoplamento a `thoth_memory`, `thoth_cognitive` ou `thoth_adapter`. |
| `02_NEURAL_MODEL/src/thoth_neural/tokenizer.py` | Tokenizador **Byte-level** UTF-8 (`V = 260`, determinístico e sem corpus) e interface mínima de vocabulário sintético para `A-Nano-Subword` (`V = 8192`) restrita a testes sintéticos de `M2-A`. | **Proibido** treinar tokenizador BPE/SentencePiece sobre corpus real em `M2-A` (reservado exclusivamente a `M3` após gate de dados). |
| `02_NEURAL_MODEL/src/thoth_neural/inference.py` | Geração causal determinística/amostrada puramente estatística sobre tensores de tokens (smoke sintético). | Sem escrita em memória; sem extração estruturada. |
| `02_NEURAL_MODEL/tests/` | Suítes automatizadas `test_param_counts.py`, `test_init_audit.py`, `test_causal_mask.py`, `test_sdpa.py`, `test_synthetic_overfit.py`, `test_ram_and_mfu_formula.py`. | 100% offline, determinísticas e com dados estritamente sintéticos. |
| `06_TRAINING/configs/` | Arquivos YAML/JSON declarativos para `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7` (apenas lotes sintéticos). | Zero caminhos ou referências a corpus real. |
| `06_TRAINING/scripts/` | `train.py` (loop sintético de validação e `EXP-N2`/`EXP-N6a`), `profile_t4.py` (`EXP-N7` com `psutil`, SDPA forçado e cálculo `MFU_approx`), `checkpoint_io.py` (salvamento atômico local + SHA-256 + `safetensors` / formato seguro). | **Nenhum treinamento em escala ou sobre dados reais**; `10_CHECKPOINTS_RELEASES/releases/` permanece bloqueado. |

### 2.4 Exclusões Explícitas de Escopo (Fora de `M2-A`)

Ficam **explicitamente proibidos** dentro de `M2-A`:
- Implementação ou execução de **`A-Small`** (`31990272` parâmetros — reservado a `M4` após evidência de `M3` conforme `D-009`).
- Qualquer download, ingestão, curadoria, tokenização ou treinamento com **corpus real** (`M3` / `05_DATASETS/` permanece bloqueado por `D-008 + D-019 + D-020` e `ATA_M0`).
- Execução dos protocolos `EXP-N3`, `EXP-N4`, `EXP-N6b` (`M3`) ou `EXP-N5`, `EXP-N8` (`M4`).
- Implementação do **Motor Cognitivo** (`03_COGNITIVE_ARCHITECTURE/` / `M2-B`) ou do **Adaptador Estruturado / Orquestrador** (`thoth_adapter` / `M5`).
- Promoção de qualquer checkpoint para `10_CHECKPOINTS_RELEASES/releases/` (reservado a `M6` conforme `D-021`).

---

## 3. Requisitos e Dependências

### 3.1 Requisitos de Ambiente e Hardware

| Perfil de Execução | Finalidade em `M2-A` | Requisitos Mínimos |
| :--- | :--- | :--- |
| **Ambiente Local Linux / Windows (CPU)** | Desenvolvimento, regressão integral de `M1` (104 testes), `test_param_counts`, `EXP-N1`, `EXP-N2` (causalidade em FP32 + smoke), testes unitários de fórmulas `EXP-N7` e empacotamento wheel. | Python `>= 3.11` (alvo validado `3.12` / `3.13` Linux compatível com Colab); RAM livre suficiente para `A-Nano` sintético; 100% offline durante os testes. |
| **Google Colab Linux x86_64 com GPU NVIDIA T4 (`sm_75`, 16 GB VRAM, ~12,7 GB RAM host)** | Execução obrigatória em hardware real de `EXP-N2` (FP16 AMP), `EXP-N6a` (200 passos FP16 AMP vs FP32) e `EXP-N7` (perfilamento real de SDPA, RAM conservadora e `MFU_approx`). | CUDA compatível com PyTorch na T4 (`sm_75`); verificação explícita de `torch.cuda.get_device_capability() == (7, 5)` registrada nos logs; zero assunção de `bfloat16` ou `FlashAttention-2`. |

### 3.2 Política de Dependências, Licenciamento (`D-019`) e Isolamento de `M1`

Todas as dependências de `M2-A` devem ser compatíveis com o regime **privado e proprietário (`D-019`)**, sem licenças copyleft fortes (GPL/AGPL) e isoladas em um grupo opcional no empacotamento para **preservar a leveza e a instalação offline do núcleo `M1`**:

| Dependência | Escopo / Grupo (`pyproject.toml`) | Licença | Finalidade em `M2-A` | Status de Governança |
| :--- | :--- | :--- | :--- | :--- |
| Núcleo `M1` (`pydantic`, `jsonschema`, `PyYAML`, `cryptography`, `rfc8785`) | Dependências base (inalteradas) | Permissivas (MIT / BSD / Apache-2.0) | Preservação integral de `thoth_memory` e `thoth_runtime` | **INALTERADO** |
| `torch` | `[project.optional-dependencies] neural` | `BSD-3-Clause` | Tensores, autograd, `SDPA`, `AMP` + `GradScaler`, `AdamW` | A pinar por perfil CPU e CUDA Colab no início da implementação de `M2-A` |
| `psutil` | `[project.optional-dependencies] neural` | `BSD-3-Clause` | Leitura real de `psutil.virtual_memory()` para política conservadora dinâmica de RAM em `EXP-N7` | Permissiva, baixo peso |
| `safetensors` *(recomendado)* | `[project.optional-dependencies] neural` | `Apache-2.0` | Serialização segura de pesos sem `pickle` em `checkpoint_io.py` | Preferencial sobre `torch.save` baseado em `pickle` |

### 3.3 Dependências e Práticas Estritamente Proibidas em `M2-A`

- **Proibido:** `transformers` (HuggingFace `AutoModel`/`from_pretrained`), `diffusers`, `accelerate` como ocultador de loop de treino, SDKs de APIs comerciais de LLM (`openai`, `anthropic`, `google-genai`, etc.) como núcleo, ou qualquer loader de pesos pré-treinados externos.
- **Proibido:** dependências com licença `GPL`/`AGPL` ou licenças incompatíveis com `D-019`.
- **Reprodutibilidade obrigatória:** lockfiles separados e verificáveis por hash (`requirements-m2a-cpu.lock` e inventário de ambiente/versões para Colab T4) mantendo intactos os lockfiles originais de `M1.2`.

---

## 4. Fronteiras de Segurança e Integridade

| Fronteira / Invariante | Regra Obrigatória em `M2-A` | Mecanismo de Garantia e Evidência |
| :--- | :--- | :--- |
| **`INV-01` — Origem 100% Própria dos Pesos (`D-003`)** | Nenhum peso pré-treinado externo pode ser baixado, carregado ou misturado ao modelo `Thoth-GPT-Modern`. | `test_init_audit.py` + `EXP-N1`: auditoria estática de imports proibidos, verificação de estatísticas de inicialização (`mean ~ 0`, `std ~ 0.02` / escala residual), distância L2 estritamente positiva entre duas sementes distintas e perda inicial `L0` coerente com `ln(V)`. |
| **`INV-02` — Separação Cognitivo-Neural e Escrita Zero em Memória (`D-020`)** | O pacote `thoth_neural` não pode importar nem gravar em `thoth_memory`, `SQLite`, `SEMANTIC` ou `PROCEDURAL`. Mantém-se `write_autonomy_enabled = false` e `PROCEDURAL = READ_ONLY`. | Teste estrutural de grafo de imports garantindo acoplamento zero de `thoth_neural -> thoth_memory` e preservação integral da política `P-MEM-01`. |
| **Bloqueio Absoluto de Dados Reais e Privacidade (`D-008`, `D-020`)** | Zero corpus real, zero dados pessoais (PII) e zero gravação em `05_DATASETS/` ou em `EPISODIC`. | Geradores determinísticos puramente sintéticos em memória para `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7`; proibição de acesso à rede nos testes automatizados. |
| **Segurança de Serialização de Checkpoints** | Proibido desserializar arquivos `pickle` arbitrários ou não confiáveis. | Adoção preferencial de `safetensors` + metadados JSON canônicos (ou, se `torch.load` for usado em teste auxiliar, obrigatoriedade estrita de `weights_only=True` com verificação prévia de SHA-256). |
| **Atomicidade e Integridade de Artefatos (`D-021`)** | Todo salvamento de checkpoint/evidência em disco deve ocorrer via escrita temporária + `fsync` + renomeação atômica + manifesto SHA-256 e teste real de recarga/restauração. | Coberto por teste dedicado em `checkpoint_io.py` (incluindo detecção fail-closed de corrupção de 1 byte no arquivo salvo). |
| **Isolamento de Rede e Propriedade (`D-019`)** | Nenhum artefato próprio (código, pesos sintéticos ou logs) pode ser publicado externamente; testes devem executar 100% offline. | Aviso `NOTICE_PROPRIETARY.md` preservado no pacote; sincronização apenas mediante autorização expressa do responsável. |

---

## 5. Contratos e Interfaces Afetados

### 5.1 Contratos `M1` (`0.7.0-draft`) — Preservação Integral Sem Quebra

Os cinco schemas JSON atualmente em `09_INTEGRATION_RUNTIME/schemas/v0.7.0/` (`common_defs.schema.json`, `entities.schema.json`, `query_decision.schema.json`, `slot_dependency_rule.schema.json`, `write_requests.schema.json`) e os pacotes `thoth_memory` e `thoth_runtime` **NÃO serão alterados de forma incompatível** em `M2-A`:

- A identificação contratual **`0.7.0-draft` permanece preservada** até deliberação formal do responsável (sem congelamento automático).
- Todos os **104 testes automatizados de `M1.2`** permanecem executáveis e obrigatórios como portão de não-regressão.

### 5.2 Interface Interna do Núcleo Neural (`thoth_neural`)

`M2-A` materializa exclusivamente a interface interna estatística pura em `02_NEURAL_MODEL/src/thoth_neural/`:
- `ThothModelConfig`: configuração imutável validada (`variant`, `vocab_size`, `d_model`, `n_layers`, `n_heads`, `n_kv_heads`, `d_ff`, `max_seq_len`, `rope_theta`, `norm_eps`, `tie_embeddings`, `seed`).
- `ThothGPTModern.forward(input_ids, ...) -> logits_fp32` (com cálculo explícito de perda Cross-Entropy em `FP32` quando `targets` for fornecido).
- `ThothGPTModern.parameter_audit() -> ParamAuditReport` retornando exatamente `N_total`, `N_emb`, `N_non_emb`, `N_rmsnorm`, `N_other_non_matmul_trainable`, `N_matmul_total` e invariante de reconciliação booleano.
- `SDPAExecutionReport`: registro auditável do backend efetivamente invocado (`EFFICIENT_ATTENTION` vs `MATH`), sem mascaramento de fallback.

### 5.3 Fronteira Futura `NeuralRequest` / `NeuralProposal` (Planejada — Sem Alteração Prematura de `0.7.0-draft`)

Conforme `THOTH_TECHNICAL_SPEC_v0.8.md` (§3) e `THOTH_INTERFACE_CONTRACTS_v0.7.md` (§5):
- Na integração completa (`M5`), o núcleo neural comunicará com o orquestrador exclusivamente via contratos quarentenados `NeuralRequest` / `NeuralProposal`, com indisponibilidade tratada por `THOTH-ERR-NEURAL-UNAVAILABLE-503` (degradação limpa para o núcleo cognitivo determinístico).
- Em `M2-A`, essa fronteira **não acopla `thoth_neural` ao runtime cognitivo nem altera os schemas `M1` existentes**. A eventual introdução de um schema aditivo `neural_io.schema.json` em `09_INTEGRATION_RUNTIME/schemas/` fica **condicionada à decisão formal do responsável sobre o congelamento de `0.7.0-draft`** (ver Seção 8).

---

## 6. Estratégia de Testes e Regressões

A validação de `M2-A` combina **três camadas obrigatórias**, todas reprodutíveis e registradas em logs brutos com manifesto SHA-256:

### Camada A — Regressão Integral Obrigatória do Baseline `M1.2`
- Reexecução completa dos **104 testes existentes de `M1.2`** em ambiente Linux (e Windows) confirmando **0 falhas e 0 modificações** nos contratos, na memória SQLite, na autenticação Ed25519, na integridade das projeções (`B04-R`) e no congelamento profundo (`B02-R`).
- Verificação de que a instalação do wheel padrão (`pip install thoth_ai_m1...`) continua funcionando fora do checkout **sem exigir `torch` instalado** para importar `thoth_memory` e `thoth_runtime`.

### Camada B — Suítes Automatizadas Unitárias e de Contrato de `M2-A` (`02_NEURAL_MODEL/tests/`)

| Suíte Planejada | Alvo de Verificação |
| :--- | :--- |
| `test_param_counts.py` | Verificação exata dos contadores de `A-Nano-Subword` (`13767552`, `N_matmul_total = 13762560`, `N_rmsnorm = 4992`) e `A-Nano-Byte` (`10721664`, `N_matmul_total = 10716672`, `N_rmsnorm = 4992`), tied weights efetivos (`data_ptr` compartilhado) e ausência de vieses/parâmetros ocultos. |
| `test_init_audit.py` | Auditoria `INV-01`: inicialização determinística com mesma `seed`, distância L2 `> 0` entre duas sementes distintas, perda inicial finita coerente com `ln(V)`, ausência de `NaN`/`Inf`, bloqueio de imports proibidos (`transformers`, `thoth_memory`, etc.). |
| `test_causal_mask.py` | Parte 1 e Parte 2 de `EXP-N2`: (1) invariância exata de `logits[:, :t+1, :]` sob perturbação arbitrária de `x[:, t+1:]` em `FP32` (`max_abs_diff == 0.0`); (2) gradiente rigorosamente `0.0` nos embeddings de posições futuras `t+1..T-1` a partir da perda em `t`. |
| `test_sdpa.py` | Verificação de seleção explícita de backend via `torch.nn.attention.sdpa_kernel`, detecção e falha controlada quando backend solicitado não estiver disponível (sem fallback silencioso) e equivalência numérica entre `MATH` e `EFFICIENT_ATTENTION` (quando em CUDA). |
| `test_synthetic_overfit.py` | Parte 3 de `EXP-N2` (em CPU e CUDA) + `checkpoint_io.py`: convergência em micro-lote sintético (`4` sequências, `T = 256`, `dropout = 0`, `weight_decay = 0`), gradientes finitos em 100% das camadas, salvamento atômico com SHA-256 e detecção de corrupção de 1 byte na recarga. |
| `test_ram_and_mfu_formula.py` | Testes determinísticos da política conservadora de RAM (`reserve_gb = max(1.5, 0.15 * ram_total_gb)`, abortamento `RUNTIME_INSUFFICIENT_FREE_RAM`), reconciliação `N_total = N_matmul_total + N_rmsnorm + N_other_non_matmul_trainable` e fórmula oficial de `FLOPs_step_total` / `MFU_approx`. |

### Camada C — Protocolos Experimentais Obrigatórios (`EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7`)
- **`EXP-N1` e `EXP-N2` (causalidade):** executáveis em CPU e GPU T4.
- **`EXP-N2` (overfit FP16 AMP), `EXP-N6a` (200 passos FP16 AMP vs FP32) e `EXP-N7` (100–500 passos T4 + CPU):** executados obrigatoriamente em **GPU NVIDIA T4 real (`sm_75`)** no Google Colab (além da linha de base em CPU), com captura completa de versões (`Python`, `PyTorch`, `CUDA`, driver NVIDIA, nome da GPU, RAM total/disponível), logs brutos e relatório de métricas reais sem extrapolações não marcadas.

---

## 7. Critérios Objetivos de Aceite de M2-A (Matriz Go / No-Go)

Baseados literalmente em `THOTH_EXPERIMENT_PLAN_v0.7.md` (§2) e na `ATA_M0`:

| ID | Critério Objetivo de Aceite | Condição Mensurável de Aprovação |
| :--- | :--- | :--- |
| **`M2A-AC-01` (`EXP-N1`)** | Contagem paramétrica exata e auditoria de inicialização | `test_param_counts()` passa com igualdade exata (`13767552` para `A-Nano-Subword` e `10721664` para `A-Nano-Byte`); `0` pesos externos; `L0` finita e coerente com `ln(V)`; distância L2 entre 2 sementes `> 0`; `0 NaN/Inf`. |
| **`M2A-AC-02` (`EXP-N2` Causal)** | Ausência absoluta de vazamento de futuro | Invariância forward: `max_abs_diff == 0.0` em `FP32` para `logits[:, :t+1, :]` ao mutar `x[:, t+1:]`; gradiente backward identicamente `0.0` em todos os embeddings de entrada `t+1..T-1` para perda na posição `t`. |
| **`M2A-AC-03` (`EXP-N2` Overfit)** | Capacidade real de otimização sintética | Sobreajuste de micro-lote sintético (`4` sequências, `T = 256`, `dropout = 0`, `wd = 0`, `FP16 AMP` na T4) demonstrando queda consistente da perda até memorização efetiva, gradientes finitos e não degenerados em 100% das camadas, `0 NaN/Inf`. |
| **`M2A-AC-04` (`EXP-N6a`)** | Estabilidade numérica `FP16 AMP + GradScaler` vs `FP32` | `200` passos sobre lotes sintéticos idênticos em `A-Nano`: `0` `NaN`/`Inf` persistentes, `grad_norm` finito em todos os passos válidos, curvas de perda coerentes entre `FP16 AMP` e `FP32`, e passos pulados pelo `GradScaler` registrados/monitorados sem piso arbitrário de `grad_scale`. |
| **`M2A-AC-05` (`EXP-N7` SDPA)** | Verificação efetiva de backend `SDPA` na T4 (`sm_75`) | Execução real em T4 testando explicitamente `sdpa_kernel(EFFICIENT_ATTENTION)` versus `MATH` **sem fallback silencioso**, registrando qual backend executou e seu throughput efetivo (`tokens/s` e `ms/step`). |
| **`M2A-AC-06` (`EXP-N7` RAM)** | Política conservadora dinâmica de RAM via `psutil` | `0` eventos de OOM (VRAM ou RAM host); pré-checagem `reserve_gb = max(1.5, 0.15 * ram_total_gb)` operacional (abortando com `RUNTIME_INSUFFICIENT_FREE_RAM` se `ram_available_start_gb <= reserve_gb`); durante o treino sintético: `ram_delta_peak_gb <= ram_available_start_gb - reserve_gb` **E** `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`. |
| **`M2A-AC-07` (`EXP-N7` MFU)** | Reconciliação paramétrica e cálculo auditável de `MFU_approx` | Igualdade `N_total = N_matmul_total + N_rmsnorm + N_other_non_matmul_trainable` verificada em código; `FLOPs_step_total = 6 * N_matmul_total * B_eff * T + 6 * L * H * d_head * T^2 * B_eff` (convenção causal útil `6x`, excluindo `RMSNorm` e `SiLU(x)*y`, declarando explicitamente se executou `MATH` `12x` ou eficiente `~7x`); `MFU_approx = (FLOPs_step_total / t_step) / (Peak_TFLOPS_ref * 10^12)` com `Peak_TFLOPS_ref = 65.0` (FP16) / `8.1` (FP32); validação de coerência em segunda duração mais longa. |
| **`M2A-AC-08` (Regressão `M1`)** | Não-regressão do baseline `M1.2` | `104/104` testes de `M1.2` verdes; zero alteração nos 5 schemas `0.7.0-draft` ou em `thoth_memory`; instalação do wheel fora do checkout funcional. |
| **`M2A-AC-09` (Evidência & Auditoria)** | Empacotamento auditável e aceite independente | Pacote de evidências `M2-A` completo (ZIP, wheel se aplicável, logs brutos CPU + T4, manifesto SHA-256 com paridade 100%, relatório de execução sem afirmações extrapoladas) submetido e aprovado em auditoria independente. |

---

## 8. Plano de Versionamento e Preservação dos Baselines

### 8.1 Regras Imutáveis de Preservação
- **Baselines estritamente imutáveis (somente leitura):**
  - `00_FOUNDATION/`, `01_RESEARCH/` (incluindo `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` — `1BC0317D...`),
  - `REV1`–`REV7.1` (`_WORKCOPY_MISSAO_01_REV7.1/`),
  - `_M1_WORKSPACE/`, `_M1_1_WORKSPACE/`, `_M1_2_WORKSPACE/`,
  - `07_EXPERIMENTS/M1_EVIDENCE_PACK_v0.7.0-draft/`, `M1_1_EVIDENCE_PACK_v0.7.0-draft/` e `M1_2_EVIDENCE_PACK_v0.7.0-draft/`.
- **Proibição de `REV8`:** nenhuma revisão arquitetural geral (`REV8`) será aberta para executar `M2-A`.
- **Isolamento de workspace:** quando a implementação de `M2-A` for expressamente autorizada, ela deverá operar em um novo diretório isolado (ex.: `_M2A_WORKSPACE/`), inicializado a partir do ZIP canônico verificado de `M1.2` (`D686280DA3414EC3B6EB5DBF52363CC4947E7325CB0880C291412DA02E4DDEC1`), e produzir seu pacote próprio em `07_EXPERIMENTS/M2A_EVIDENCE_PACK_<versao>/`.
- **Bloqueio de releases:** `10_CHECKPOINTS_RELEASES/releases/` permanece vazio/bloqueado até aprovação de `M6` (`D-021`).

### 8.2 Estratégia de Versionamento (Sem Congelamento Automático de `0.7.0-draft`)

A tabela abaixo preserva a prerrogativa exclusiva do responsável do projeto sobre o congelamento de contratos:

| Dimensão | Estado Atual (Pré-implementação de `M2-A`) | Opções para Deliberação do Responsável antes de Iniciar `M2-A` |
| :--- | :--- | :--- |
| **Versão contratual (Schemas `M1`)** | **`0.7.0-draft`** (mantida sem congelamento automático) | **Opção A (Recomendada antes ou em paralelo à abertura de `M2-A`):** congelamento formal pelo responsável em `0.7.0` após o encerramento de `M1`, mantendo os 5 schemas imutáveis. **Opção B:** manter `0.7.0-draft` durante `M2-A`, uma vez que `M2-A` não modifica os schemas `M1`. |
| **Versão técnica do pacote de desenvolvimento `M2-A`** | Não emitida (`M1.2` encerrou em `0.7.0.dev3`) | Adotar série técnica explícita e distinta da linha `M1` (ex.: `0.8.0.dev1` se `0.7.0` for congelado para `M1`, ou `0.7.0.dev4` / pacote modular `thoth-neural` dedicado), sempre registrando no manifesto SHA-256 o hash exato do baseline `M1.2` herdado e distinguindo claramente qualquer wheel canônico de eventuais builds locais auxiliares (lição aprendida `O-01`). |

---

## 9. Riscos e Critérios de Interrupção (Kill Switches / Stop-Go)

Qualquer ocorrência de um critério de interrupção abaixo **suspende imediatamente o avanço de `M2-A`**, exige registro técnico objetivo da causa-raiz e requer deliberação do responsável antes de prosseguir:

| ID | Risco Técnico / Governança | Gatilho Objetivo de Interrupção (Stop-Go) | Mitigação e Ação de Contenção |
| :--- | :--- | :--- | :--- |
| **`R-M2A-01`** | **Fallback silencioso ou incompatibilidade de `SDPA` na T4 (`sm_75`)** | `sdpa_kernel(EFFICIENT_ATTENTION)` falhar ou cair silenciosamente em `MATH` sem detecção, ou throughput real inviabilizar o orçamento de `M3`. | Proibir fallback silencioso em `layers.py`/`profile_t4.py`; medir explicitamente `EFFICIENT_ATTENTION` e `MATH` em `EXP-N7` e reportar números reais ao responsável antes de qualquer decisão sobre `M3`. |
| **`R-M2A-02`** | **Exaustão de RAM host no Colab ou OOM de VRAM na T4** | Disparo de `RUNTIME_INSUFFICIENT_FREE_RAM`, qualquer OOM em GPU/RAM, ou violação de `ram_used_peak_gb <= min(0.80 * ram_total_gb, ram_total_gb - reserve_gb)`. | Interromper imediatamente o perfilamento; ajustar micro-batch / acumulação de gradientes / gerenciamento de buffers sintéticos e repetir `EXP-N7` integralmente com registro da causa. |
| **`R-M2A-03`** | **Instabilidade numérica em `FP16 AMP + GradScaler`** | Ocorrência de `NaN`/`Inf` persistentes em `EXP-N6a`, divergência severa da curva de perda frente a `FP32` puro ou colapso contínuo de passos válidos. | Verificar promoção obrigatória para `FP32` em `RMSNorm`, `RoPE`, logits e Cross-Entropy, revisar escala residual `1 / sqrt(2 * L)` e `eps`; não mascarar com pisos artificiais de `grad_scale`. |
| **`R-M2A-04`** | **Vazamento causal silencioso (máscara ou RoPE incorreto)** | Qualquer `max_abs_diff > 0.0` em `FP32` no teste forward de `EXP-N2` ou qualquer gradiente não nulo em embeddings futuros `t+1..T-1`. | Bloqueio absoluto de `M2-A`; proibido avançar para `EXP-N6a`/`EXP-N7` enquanto a causalidade exata não for matematicamente restaurada e retestada. |
| **`R-M2A-05`** | **Regressão ou contaminação do baseline `M1.2`** | Falha de qualquer um dos 104 testes `M1.2`, acoplamento `thoth_neural -> thoth_memory`, ou exigência de `torch` para importar o núcleo `M1`. | Reverter imediatamente qualquer alteração ofensora; manter isolamento estrito em `[project.optional-dependencies] neural` e zero acoplamento entre camadas. |
| **`R-M2A-06`** | **Desvio de escopo para corpus real, pesos externos ou `A-Small`** | Qualquer tentativa de download/leitura de corpus real, uso de checkpoint pré-treinado, chamada a API externa de IA ou execução de `A-Small` em `M2-A`. | Parada imediata por violação de `ATA_M0` (`D-003`, `D-008`, `D-009`, `D-019`, `D-020`); somente dados 100% sintéticos são admitidos em `M2-A`. |
| **`R-M2A-07`** | **Preempção de sessão Colab ou corrupção de artefato/checkpoint** | Interrupção de sessão T4 durante `EXP-N7` deixando artefatos parciais ou divergência de SHA-256 na verificação pós-execução. | Garantir escrita atômica local + verificação SHA-256 (`D-021`) e descartar execuções truncadas; aceitar apenas execuções completas com logs íntegros. |

---

## 10. Resumo de Prontidão e Próximo Portão

Este planejamento cobre integralmente os nove pontos exigidos pelo parecer independente de `07/12/2026`, mantendo total aderência à `REV7.1`, à `ATA_M0` e ao baseline aceito `M1.2`.

**Nenhuma implementação de `M2-A` foi iniciada.** O avanço para a etapa de código e execução experimental de `M2-A` depende exclusivamente de:
1. Aprovação deste documento de planejamento pelo responsável do THOTH.ai (e eventual auditoria independente);
2. Definição expressa quanto à manutenção ou congelamento de `0.7.0-draft` (Seção 8.2);
3. Autorização formal de execução da missão de implementação `M2-A` (estritamente sintética, mantendo `M2-B`, `M3` e corpus real bloqueados até autorizações próprias).
