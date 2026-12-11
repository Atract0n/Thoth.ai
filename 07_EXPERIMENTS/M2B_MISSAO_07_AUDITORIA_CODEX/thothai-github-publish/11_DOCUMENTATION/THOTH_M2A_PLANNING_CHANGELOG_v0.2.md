# THOTH.ai — Relatório de Alterações do Planejamento M2-A (`v0.1-draft` -> `v0.2-draft`)

**Documento:** `THOTH_M2A_PLANNING_CHANGELOG_v0.2.md`  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2A_PLANNING_CHANGELOG_v0.2.md`  
**Data:** 08/12/2026  
**Missão:** `M2-A.1` — Refinamento Final da Especificação do Núcleo Neural  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública nesta fase)  
**Versão contratual preservada:** `0.7.0-draft` (**mantida sem congelamento automático**)  
**Versão técnica única recomendada para a futura implementação M2-A:** `0.7.0.dev4`  
**Escopo:** Exclusivamente documental (**ZERO código, ZERO instalação de dependências, ZERO download de datasets, ZERO treinamento, ZERO sincronização com o Google Drive**)  

---

## 1. Resumo Executivo da Revisão `M2-A.1`

A revisão documental `v0.2-draft` ([`THOTH_M2A_PLANNING_SPEC_v0.2-draft.md`](file:///C:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.2-draft.md)) refina a especificação inicial preservada ([`THOTH_M2A_PLANNING_SPEC_v0.1-draft.md`](file:///C:/Users/llipper.ink/Desktop/Thoth.ai/Thoth.ai/11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.1-draft.md)) para fechar integralmente os cinco achados (`B01`–`B05`) apontados pela auditoria independente do ChatGPT, formalizar os dez requisitos complementares e estruturar a futura implementação de `M2-A` em quatro etapas (`Etapas A–D`), sem alterar a arquitetura aprovada na `REV7.1`, sem criar `REV8` e sem modificar nenhum baseline anterior.

---

## 2. Matriz de Resolução dos Achados da Auditoria (`B01`–`B05`)

| Achado | Lacuna Identificada em `v0.1-draft` | Resolução Exata Implementada em `v0.2-draft` | Seção em `v0.2-draft` |
| :--- | :--- | :--- | :--- |
| **`B01` — Configuração neural completa** | `P_bloco_matmul` e `P_bloco_total` estavam misturados na mesma célula; faltavam especificações explícitas e justificadas de `rope_theta`, `norm_eps`, `lr`, `scheduler`, `warmup`, `dropout`, `AdamW eps`, `gradient clipping`, `batch_size`, `G_acc`, `seeds`, política de determinismo, precisão por operação e distinção entre pesos aleatórios e inicialização determinística de `RMSNorm`. | Separados formalmente `P_bloco_mha_matmul = 589824`, `P_bloco_ffn_matmul = 1179648`, `P_bloco_matmul = 1769472`, `P_bloco_rmsnorm = 768`, `P_bloco_total = 1770240`, `N_non_emb_matmul = 10616832`, `N_rmsnorm = 4992` e `N_non_emb = 10621824`. Definidos e justificados todos os 15 hiperparâmetros e regras de precisão, com `tie_embeddings = true` como invariante obrigatório, distinção clara entre inicialização aleatória (`Normal(0, 0.02)` + escala residual `1/sqrt(12)`) e `RMSNorm.weight = 1.0` determinístico, e classificação explícita de cada valor novo como **`PROPOSTA EXPERIMENTAL (M2-A.1)`**. | Seção 2 (§2.1, §2.2, §2.3) |
| **`B02` — Critérios quantitativos de aprovação** | Critérios de `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7` continham expressões qualitativas ("coerente com `ln(V)`", "memorização efetiva", "curvas coerentes") e não especificavam gerador de lotes nem garantia contra alvos incompatíveis. | Eliminados todos os termos subjetivos com limiares pré-registrados: `\|L0 - ln(V)\| <= 0.50` nats + faixas de `std` + `L2 > 1.0`; overfit sintético com `prefix_unique_overfit` (`prefix_conflict_count == 0`, piso de Bayes `0.0`), `max_steps = 300`, `final_loss <= 0.10` nats, redução `>= 95%`, `accuracy >= 99.0%` (`>= 1014/1024`); `EXP-N6a` com `effective_optimizer_steps >= 180/200`, `max_consecutive_skipped_steps <= 5`, tolerância inicial `<= 1e-2`, final relativa `<= 5.0%` e absoluta `<= 0.15` nats (sem piso artificial de `grad_scale`); repetição `EXP-N7 <= 15%`. Incluída cláusula anti-ajuste retrospectivo. | Seção 3 (§3.3) e Seção 5 (§5.1) |
| **`B03` — Causalidade forward e backward** | Faltava explicitar o mecanismo autograd exato de captura das ativações de embedding por posição (evitando `W_emb.grad`), o conjunto de cortes `t`, os controles negativos e o alinhamento `input_ids`/`targets`. | Formalizados: (1) alinhamento único `input_ids = seq[:, :-1]` / `targets = seq[:, 1:]`; (2) teste forward em `FP32`, `dropout = 0.0`, `t in {0, 1, 32, 62}`, `max_abs_diff == 0.0` + não-degenerescência futura; (3) teste backward exclusivamente sobre `h_emb` `(B, T, d_model)` via `retain_grad()` (proibindo `W_emb.grad` como evidência causal); (4) três controles negativos obrigatórios (`NC-1` forward não causal, `NC-2` backward não causal, `NC-3` desalinhamento de alvos). | Seção 4 (§4.1–§4.4) |
| **`B04` — Instrumentação de hardware** | Faltavam procedimento de pinning/compatibilidade, definição de `B_eff`, passos de warmup/medição, sincronização CUDA, frequência de amostragem de RAM, distinção RAM global vs processo, padronização de unidades (`GiB`), métricas de VRAM alocada/reservada e protocolo explícito caso um backend `SDPA` esteja indisponível. | Formalizados todos os pontos: procedimento documental de pinning/sonda `sm_75` (sem instalar agora), `B_eff = 32` (`8 x 4`) na T4, `warmup = 20` + `100` (2x) + `300` passos, `torch.cuda.synchronize()` + eventos CUDA, amostragem de RAM por passo + `250 ms` (`4 Hz`), unidades unificadas em `GiB (1024^3 bytes)`, separação entre `psutil.virtual_memory()` (2 desigualdades normativas preservadas) e `Process().memory_info().rss`, `vram_allocated_peak_gb`/`vram_reserved_peak_gb`, fórmula oficial `FLOPs_step_total` (`6x`) + registro separado do backend efetivo (`~7x`/`12x`), teste forçado `sdpa_kernel([backend])` com tolerâncias numéricas e escalonamento obrigatório sem mascarar indisponibilidade. | Seção 6 (§6.1–§6.3) |
| **`B05` — Viabilidade experimental** | Os critérios de conclusão de `M2-A` e a avaliação de viabilidade de `M3` não estavam segregados em dois portões formais independentes. | Criada matriz explícita de dois portões separados: **Portão 1 (Aceite Técnico de `M2-A`)**, baseado apenas na correção da engenharia sintética sem piso arbitrário de velocidade, e **Portão 2 (Viabilidade e Autorização de `M3`)**, dependente de medições reais pós-`EXP-N7`, orçamento computacional, custo, aprovação humana e gate `D-008 + D-019 + D-020`. Declarado expressamente que `M2-A` não libera `M3` automaticamente. | Seção 8 |

---

## 3. Matriz dos 10 Requisitos Complementares (`RC-01`–`RC-10`)

| ID | Requisito Complementar | Onde Foi Formalizado em `v0.2-draft` | Síntese da Especificação |
| :--- | :--- | :--- | :--- |
| **`RC-01`** | 4 tokens especiais da variante Byte e IDs exatos | Seção 3 (§3.1) | `0=<PAD>`, `1=<BOS>`, `2=<EOS>`, `3=<UNK>`, `4..259` = bytes UTF-8 `0x00..0xFF` (`V = 260`). |
| **`RC-02`** | Tratamento de UTF-8 e política `encode`/`decode` | Seção 3 (§3.1) | `encode` em UTF-8 estrito sem normalização silenciosa; `decode` valida `[0, 259]`, suporta `skip_special_tokens`, `errors="replace"` padrão e `errors="strict"` para roundtrip sem perda. |
| **`RC-03`** | Vocabulário sintético Subword sem tokenizer pré-treinado | Seção 3 (§3.2) | `SyntheticSubwordTokenizer` (`V = 8192`: `0..3` especiais + `TOK_0004..TOK_8191`), proibindo qualquer tokenizer pré-treinado ou treinado em corpus real em `M2-A`. |
| **`RC-04`** | Gerador determinístico de lotes sintéticos | Seção 3 (§3.3) | `SyntheticBatchGenerator` isolado em `torch.Generator(device="cpu")` com modos `uniform_non_special`, `prefix_unique_overfit` (`prefix_conflict_count == 0`) e `structured_markov_stream`. |
| **`RC-05`** | Auditoria de licenças diretas e transitivas | Seção 7 (§7.1) | Protocolo de geração de `THIRD_PARTY_LICENSES_M2A.md` via `importlib.metadata` cobrindo 100% dos pacotes diretos e transitivos, garantindo zero `GPL`/`AGPL` sob `D-019`. |
| **`RC-06`** | Formato `safetensors` + metadados seguros + SHA-256 | Seção 7 (§7.2) | Pesos exclusivamente em `.safetensors` com deduplicação explícita de `tie_embeddings` (`tok_emb.weight` único + metadado JSON `tied_weights`), `checkpoint_meta.json` sem `pickle` e manifesto SHA-256. |
| **`RC-07`** | Salvamento atômico e restauração fail-closed | Seção 7 (§7.2) | Fluxo `tmp` + `fsync` + `os.replace` + `fsync` de diretório + verificação SHA-256 pré-load + teste de adulteração de 1 byte (`CheckpointIntegrityError`) e re-vinculação `data_ptr()`. |
| **`RC-08`** | Estratégia única de versionamento técnico | Seção 9 (§9.1) | Versão técnica única recomendada **`0.7.0.dev4`**, mantendo versão contratual **`0.7.0-draft`** intacta sem congelamento automático. |
| **`RC-09`** | Preservação integral dos 104 testes e contratos `M1.2` | Seção 7 (§7.3) e Seção 9 (§9.2) | 5 schemas `0.7.0-draft` inalterados, `104/104` testes obrigatórios e wheel fora do checkout funcional sem `torch` (`103 passed, 1 skipped`). |
| **`RC-10`** | Distinção entre CPU, GPU real e verificações documentais | Seção 9 (§9.3) e Seção 10 (§10.2) | Taxonomia fechada `CPU_AUTOMATED` vs `GPU_T4_REAL` vs `DOCUMENTARY_ONLY`, proibindo substituir evidência T4 real por CPU. |

---

## 4. Registro Explícito das Novas Propostas Experimentais Introduzidas em `M2-A.1`

Todos os valores listados abaixo são **novos em `v0.2-draft`** e classificados expressamente como **`PROPOSTA EXPERIMENTAL (M2-A.1 — ainda não validada empiricamente)`** (não alteram nenhuma decisão fundamental de `M0` nem a arquitetura da `REV7.1`):

| Item Novo | Valor Proposto | Justificativa Técnica |
| :--- | :--- | :--- |
| `rope_theta` | `10000.0` (FP32) | Padrão RoPE adequado ao contexto nominal `T = 512` sem necessidade de escalonamento NTK/YaRN. |
| `norm_eps` | `1e-5` (FP32) | Piso conservador contra divisão instável em `RMSNorm` sob regime misto `FP16 AMP`. |
| `learning_rate` / `scheduler` | `EXP-N2`: `1e-3` constante (`warmup=0`); `EXP-N6a`/`EXP-N7`: `3e-4` pico, warmup linear `20` passos + cosseno até `3e-5` | Separa diagnóstico puro de memorização (`EXP-N2`) de rampa realista com `GradScaler` (`EXP-N6a`/`EXP-N7`). |
| `AdamW eps` e `gradient_clipping` | `eps = 1e-8` (estados FP32); `max_norm = 1.0` pós-`unscale_` | Estabilidade padrão em `AdamW` com pesos mestres em FP32 + contenção de picos de norma. |
| `seeds` | `seed = 42`, `seed_alt = 1337`, `data_seed = 20260712` | Desacoplamento explícito entre PRNG de pesos e gerador de dados sintéticos em CPU. |
| `B_eff` em `EXP-N7` | T4: `B_micro = 8, G_acc = 4` (`B_eff = 32, T = 512`); CPU smoke: `B_micro = 2, G_acc = 1, T = 128` | Exercita acumulação real de gradientes na T4 com plano de redução segura (`4 x 8`) preservando `B_eff = 32`. |
| Limiares `EXP-N1` | `\|L0 - ln(V)\| <= 0.50` nats; `std(W_emb) in [0.018, 0.022]`; `std(W_o/W_down) in [0.0045, 0.0072]`; `L2 > 1.0` | Faixas calibradas analiticamente para `Normal(0, 0.02)` + `RMSNorm=1.0` (`E[L0] ~ ln(V) + 0.08`), bloqueando inicialização nula/corrompida. |
| Limiares `EXP-N2` (overfit) | `max_steps = 300`, `final_loss <= 0.10` nats, redução `>= 95%`, `accuracy >= 99.0%` (`>= 1014/1024`), `prefix_conflict_count == 0` | Piso teórico de Bayes garantidamente `0.0`; critérios rígidos e alcançáveis por modelo de `10M`–`14M` em `4` sequências. |
| Limiares `EXP-N6a` | `effective_optimizer_steps >= 180/200`, `max_consecutive_skipped_steps <= 5`, `step 0 <= 1e-2`, média últimos 20 `<= 5.0%` e `<= 0.15` nats, passo individual `k >= 20 <= 0.50` nats | Monitora saúde efetiva do `GradScaler` sem violar a proibição normativa de piso artificial de `grad_scale`. |
| Janelas e tolerâncias `EXP-N7` / `SDPA` | `warmup = 20`, `measure_1 = 100` (2x), `measure_2 = 300`, repetição `<= 15%`, amostragem RAM por passo + `250 ms`, `SDPA` equivalência `FP32 <= 1e-4` / `FP16 <= 2e-2` | Garante cronometragem sincronizada, captura picos intra-passo e impede mascaramento de divergência entre backends. |
| Tokens especiais Byte (`V=260`) e Subword sintético (`V=8192`) | `0=<PAD>, 1=<BOS>, 2=<EOS>, 3=<UNK>`; Byte `4..259 = byte + 4`; Subword `4..8191 = TOK_0004..TOK_8191` | Elimina ambiguidade de IDs e evita qualquer dependência de tokenizers externos ou corpus real em `M2-A`. |
| Deduplicação `tie_embeddings` em `safetensors` | Persistir `tok_emb.weight` único + metadado JSON `tied_weights` + re-vinculação explícita no reload | Evita erro nativo do `safetensors` com tensores que compartilham armazenamento de memória. |
| Versão técnica única de `M2-A` | `0.7.0.dev4` (mantendo `0.7.0-draft` contratual) | Alinhamento linear único com `0.7.0.dev3` (`M1.2`) sem congelamento automático de contratos. |

---

## 5. Limitações Remanescentes e Confirmação de Preservação dos Baselines

### 5.1 Limitações Remanescentes
1. Nenhum código de `M2-A` foi implementado e nenhum experimento (`EXP-N1`, `EXP-N2`, `EXP-N6a`, `EXP-N7`) foi executado nesta missão documental.
2. As versões exatas de `torch`, `CUDA`, `psutil` e `safetensors` e a auditoria real de licenças transitivas (`THIRD_PARTY_LICENSES_M2A.md`) só serão congeladas no início das Etapas A e C, quando a implementação for autorizada.
3. A disponibilidade efetiva de `SDPBackend.EFFICIENT_ATTENTION` na T4 (`sm_75`) do Google Colab e os números reais de `tokens/s`, `ms/step`, VRAM e `MFU_approx` dependem integralmente da execução em hardware real na Etapa C.

### 5.2 Confirmação de Preservação Integral dos Baselines e Restrições

Todos os documentos e pacotes anteriores permanecem **100% intactos e verificados**:
- `11_DOCUMENTATION/THOTH_M2A_PLANNING_SPEC_v0.1-draft.md`: preservada (`32088 B`, SHA-256 `545064127FBC95EDB5E26D489124EB410D29FE7CCBC578F68432E24FC74DA180`);
- `11_DOCUMENTATION/THOTH_M1_TECHNICAL_CLOSURE_RECORD_v1.0.md`: preservado (`17638 B`, SHA-256 `E331A5EE5AF0B0F693D82F6FD0080AD920B93F88AB207131E21AA5F59CB80562`);
- `M1.2` (`0.7.0.dev3`): ZIP `120034 B` (`D686280DA3414EC3B6EB5DBF52363CC4947E7325CB0880C291412DA02E4DDEC1`) e Wheel canônico `71900 B` (`EDBB4CC275D2D4C67358380407C6952BDCD5F3F6EA2DF175CA8A539C8C20CBA9`) preservados;
- `M1`, `M1.1`, `REV1`–`REV7.1` e Adendo Formal (`1BC0317D952CC6FF2778096A0F6D537136D0EA2C6FBFCAD848A5C586E55BF8BD`): preservados;
- Restrições cumpridas integralmente: zero código implementado, zero dependências instaladas, zero datasets baixados, zero `REV8`, `0.7.0-draft` sem congelamento automático, `M2-B`/`M3`–`M6`/treinamento bloqueados e zero sincronização com o Google Drive sem autorização expressa.
