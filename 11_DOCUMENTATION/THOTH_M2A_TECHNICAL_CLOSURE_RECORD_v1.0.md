# THOTH_M2A_TECHNICAL_CLOSURE_RECORD_v1.0 — Registro Formal de Encerramento Técnico do Marco M2-A

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco encerrado:** **M2-A** — Motor Neural Base `Thoth-GPT-Modern` (`A-Nano-Subword` e `A-Nano-Byte`, exclusivamente sintético)  
**Baseline técnico aceito:** **`0.7.0.dev6`**  
**Versão contratual vigente:** **`0.7.0-draft`** *(preservada integralmente, sem congelamento automático)*  
**Status do marco:** **ENCERRADO E APROVADO TECNICAMENTE** *(por deliberação expressa do responsável humano com base no Parecer Final de Aceite Independente do ChatGPT)*  
**Data do registro:** 08/12/2026  
**Localização oficial:** `11_DOCUMENTATION/THOTH_M2A_TECHNICAL_CLOSURE_RECORD_v1.0.md`

---

## 1. Deliberação Formal do Responsável e Decisão de Encerramento

Em conformidade com a **Ordem da Missão 04** emitida pelo responsável humano do projeto THOTH.ai e apoiada no **Parecer Final de Aceite Independente do ChatGPT** (`THOTH_M2A_FINAL_INDEPENDENT_ACCEPTANCE_DEV6.md`, a ser depositado pelo responsável em `11_DOCUMENTATION/`):

> *"Aprovo expressamente o encerramento técnico de M2-A, conforme o Parecer Final de Aceite Independente do ChatGPT. Reconheço os seguintes resultados: 152/152 testes registrados no Colab; 17/17 regressões focalizadas reproduzidas independentemente; EXP-N1, EXP-N2, EXP-N6a e EXP-N7 aprovados nas duas variantes; correções F-01 a F-09 aceitas; integridade dos artefatos e checkpoints verificada; zero bloqueadores identificados no escopo auditado. Não autorizo a criação de DEV7 para novas correções de M2-A sem evidência concreta de necessidade."*

### 1.1 Determinações Vinculantes do Encerramento

1. **Baseline técnico congelado de M2-A:** `0.7.0.dev6` é reconhecido como o baseline técnico aceito de M2-A, substituindo `0.7.0.dev4` e `0.7.0.dev5` como referência ativa da linha neural de laboratório, mantendo intactos todos os baselines anteriores.
2. **Preservação contratual:** a versão contratual `0.7.0-draft` permanece preservada sem congelamento automático nesta etapa.
3. **Proibição de `DEV7` sem evidência:** não está autorizada a criação de `0.7.0.dev7` para novas correções de M2-A na ausência de evidência concreta de defeito ou necessidade.
4. **Independência entre aceite de M2-A e liberação de M3 (`D-008 + D-019 + D-020`):** o encerramento técnico de M2-A **não autoriza** ingestão de corpus real, treinamento linguístico em escala, início de `M3`–`M6`, publicação pública ou promoção de artefatos para `10_CHECKPOINTS_RELEASES/releases/`.
5. **Preservação da separação neural/cognitivo:** o encerramento de M2-A libera exclusivamente a **preparação documental** do marco `M2-B` (motor cognitivo próprio em CPU pura, sem dependência de PyTorch ou GPU).

---

## 2. Linha de Evolução, Auditoria Independente e Correções `F-01`–`F-09`

O marco M2-A partiu do baseline M1.2 aprovado (`0.7.0.dev3`, `104/104` testes de memória/contratos imutáveis preservados integralmente) e passou por três ciclos auditados de engenharia e verificação independente:

| Versão Técnica | Workspace Git Isolado | Commits (Origem -> Final) | Escopo e Achados Fechados | Estado Final |
|---|---|---|---|---|
| `0.7.0.dev4` | `_M2A_WORKSPACE/` | Baseline inicial M2-A sobre M1.2 | Implementação inicial de `02_NEURAL_MODEL` e `06_TRAINING`; submetido a auditoria independente do ChatGPT. | Histórico preservado |
| `0.7.0.dev5` | `_M2A_DEV5_WORKSPACE/` | Patch corretivo sobre `dev4` | Fechamento de **`F-01` a `F-08`** (avaliação causal/FP16, determinismo de stream Markov, validação de checkpoint atômico, contagem exata de parâmetros e MFU `N_matmul_total`, paridade wheel/ZIP, licenças e documentação). Na execução em T4 (`EXP-N1`, `EXP-N2`, `EXP-N6a` aprovados), o mecanismo de `EXP-N7` foi interrompido preventivamente por ausência de interrupção cooperativa em tempo real no guardrail de RAM. | Histórico preservado |
| **`0.7.0.dev6`** | **`_M2A_DEV6_WORKSPACE/`** | `13cd3e3821fedeea643572c32ecbc40f7b937e21` -> `09e59997c2ebb80524e0d76f7a21330caf80b996` | Correção focalizada única **`F-09`** (`10` arquivos alterados; `71/80` arquivos do pacote idênticos byte a byte a `dev5`; `40/40` arquivos do núcleo M1.2 imutáveis intactos): guardrail ativo e cooperativo de RAM durante `EXP-N7` em `06_TRAINING/scripts/metrics.py` e `06_TRAINING/scripts/profile_t4.py`, com dupla desigualdade normativa (`reserve = max(1.5, 0.15 * RAM_total)`, `RAM_delta_peak <= RAM_available_start - reserve` e `RAM_used_peak <= min(0.80 * RAM_total, RAM_total - reserve)`), checagem pré-alocação, amostragem assíncrona a cada `250 ms` + por passo, sinalização *thread-safe* persistente e parada cooperativa segura. | **ACEITO E ENCERRADO** |

### 2.1 Resumo Consolidado da Verificação Automatizada (`0.7.0.dev6`)

| Ambiente de Verificação | Plataforma / Runtime | Resultado | Evidência Registrada |
|---|---|---|---|
| **Colab Pro Tesla T4 (`sm_75`)** | Linux 6.6.159+, Python 3.13.16, PyTorch `2.14.1+cu130`, CUDA 13.0 | **`152 passed`** (`236,95 s`) | `colab_pytest_full.log` (`SHA-256: 460F99A3...`) |
| **Linux Ubuntu 24.04 (CPU)** | Python 3.12 | **`152 passed`** (`401,72 s`) | `M2A_DEV6_PYTEST_LINUX_PY312.log` (`SHA-256: BD24ED84...`) |
| **Windows Local (CPU)** | Python 3.15 | **`152 passed`** (`412,39 s`) | `M2A_DEV6_PYTEST_WINDOWS_PY315.log` (`SHA-256: C05D63B9...`) |
| **Linux Alpine sem PyTorch (Regressão M1.2)** | Python 3.12 sem `torch` instalado | **`104 passed`** (`0` dependências neurais) | `M2A_DEV6_M1_REGRESSION_LINUX_PY312_NO_TORCH.log` (`SHA-256: 389042C1...`) |
| **Wheel fora do checkout (sem PyTorch)** | `thoth_ai_m1-0.7.0.dev6-py3-none-any.whl` | **`103 passed, 1 skipped`** (paridade `38/38` com ZIP) | `M2A_DEV6_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH_LOG.txt` (`SHA-256: 34490DB8...`) |
| **Auditoria Independente ChatGPT** | Reprodução independente em ambiente isolado | **`17/17` regressões focalizadas reproduzidas** | `THOTH_M2A_FINAL_INDEPENDENT_ACCEPTANCE_DEV6.md` *(a ser depositado pelo responsável)* |

---

## 3. Evidências Reais da Etapa C em GPU NVIDIA Tesla T4 (`sm_75`)

### 3.1 Ambiente Real Verificado (`colab_env_probe.json` e `colab_nvidia_smi.txt`)

- **GPU física confirmada:** `NVIDIA Tesla T4`, compute capability **`7.5 (sm_75)`**, `1` dispositivo, `bf16_native_supported = false`, `flash_attention_forced_available = false`.
- **VRAM:** `14,5632 GiB` total (`15.360 MiB` no `nvidia-smi`), `13,5779 GiB` livres no probe inicial.
- **RAM do host:** `12,6714 GiB` total, `10,1617 GiB` disponíveis no probe inicial (`reserve = 1,9007 GiB`).
- **CPU:** `2` vCPUs lógicas (`Linux-6.6.159+-x86_64-with-glibc2.39`).
- **Software:** Python `3.13.16`, PyTorch `2.14.1+cu130`, CUDA `13.0`, cuDNN `92801`, NVIDIA Driver `580.82.07`, `safetensors 0.8.0`, `psutil 5.9.5`.

### 3.2 Resultados Consolidados dos Protocolos (`8/8` Gate Agregado = `True`)

| Protocolo | Variante | Resultado | Principais Métricas Medidas na Tesla T4 | Critério / Verificação |
|---|---|---|---|---|
| **EXP-N1** | `A-Nano-Subword` | **PASSED** | `13.768.448` parâmetros exatos (`d_model=384, n_layers=6, n_heads=6, n_kv_heads=2, vocab=8192`, weight tying ativo), `0` NaN/Inf, checagem estrutural de tensores e `N_matmul_total`. | Aprovado |
| **EXP-N1** | `A-Nano-Byte` | **PASSED** | `10.722.560` parâmetros exatos (`vocab=260`, mesmo backbone GQA/RoPE/SwiGLU/RMSNorm), `0` NaN/Inf, checagem estrutural completa. | Aprovado |
| **EXP-N2** | `A-Nano-Subword` | **PASSED** | **Causalidade (`cut_t in {0, 1, 32, 62}`):** `fwd_prefix_max_abs_diff = 0.0`, `bwd_future_emb_act_max_abs_grad = 0.0`, `fwd_future > 2.52`, `bwd_present > 0.79`. **Overfit FP16 AMP:** `93` passos, loss `9.0861 -> 0.0277` (`-99,70%`), next-token acc `99,51%` (`1019/1024`), `0` conflitos de prefixo, `0` NaN/Inf. | Aprovado |
| **EXP-N2** | `A-Nano-Byte` | **PASSED** | **Causalidade (`cut_t in {0, 1, 32, 62}`):** `fwd_prefix_max_abs_diff = 0.0`, `bwd_future_emb_act_max_abs_grad = 0.0`, `fwd_future > 2.27`, `bwd_present > 0.79`. **Overfit FP16 AMP:** `47` passos, loss `5.6502 -> 0.0296` (`-99,48%`), next-token acc `99,41%` (`1018/1024`), `0` conflitos de prefixo, `0` NaN/Inf. | Aprovado |
| **EXP-N6a** | `A-Nano-Subword` | **PASSED** | `200/200` passos sintéticos Markov (`100%` paridade SHA-256 de batches, `0` skipped, `grad_scale = 65536.0`): `step0_abs_diff = 6.676e-6`, `last20_abs_diff = 1.248e-5`, `last20_rel_diff = 4.819e-6`, `post_warmup_max_abs_diff = 3.171e-4`, `net_drop_fp16 = 6.5066` (`28.486 tok/s` FP16 vs. `20.736 tok/s` FP32). | Aprovado (`13/13` checks) |
| **EXP-N6a** | `A-Nano-Byte` | **PASSED** | `200/200` passos sintéticos Markov (`100%` paridade SHA-256 de batches, `0` skipped, `grad_scale = 65536.0`): `step0_abs_diff = 3.815e-6`, `last20_abs_diff = 1.067e-6`, `last20_rel_diff = 6.085e-7`, `post_warmup_max_abs_diff = 6.223e-5`, `net_drop_fp16 = 3.8887` (`30.774 tok/s` FP16 vs. `20.328 tok/s` FP32). | Aprovado (`13/13` checks) |
| **EXP-N7** | `A-Nano-Subword` | **PASSED** | Paridade SDPA FP32 `1.013e-6 / 9.537e-7`, FP16 `1.291e-3 / 4.578e-5`. **`EFFICIENT_ATTENTION`:** `p50 = 1661,14 / 1633,88 / 1640,14 ms` (`9.863,1 tok/s`, VRAM `1,2603 / 1,3242 GiB`, RAM pico `2,5017 GiB`, repetibilidade `1,64% / 1,26%`, MFU aprox. `1,360%`). **`MATH`:** `p50 = 1665,29 / 1694,86 / 1697,19 ms` (`9.838,5 tok/s`, VRAM `1,5898 / 1,6602 GiB`, repetibilidade `1,78% / 1,92%`, MFU aprox. `1,357%`). **`fp32_ref`:** `1707,60 ms` (VRAM `1,7546 / 1,8633 GiB`, MFU `10,620%`). `0` OOM, `ram_guardrail_not_aborted = True`. | Aprovado (`8/8` checks) |
| **EXP-N7** | `A-Nano-Byte` | **PASSED** | Paridade SDPA FP32 `9.537e-7 / 0.0`, FP16 `1.178e-3 / 5.102e-5`. **`EFFICIENT_ATTENTION`:** `p50 = 1605,35 / 1607,92 / 1612,78 ms` (`10.205,9 tok/s`, VRAM `0,7427 / 0,8066 GiB`, RAM pico `2,5025 GiB`, repetibilidade `0,16% / 0,46%`, MFU aprox. `1,121%`). **`MATH`:** `p50 = 1690,03 / 1656,59 / 1660,42 ms` (`9.694,5 tok/s`, VRAM `1,1239 / 1,2676 GiB`, repetibilidade `1,98% / 1,75%`, MFU aprox. `1,065%`). **`fp32_ref`:** `1681,30 ms` (VRAM `1,2575 / 1,3965 GiB`, MFU `8,587%`). `0` OOM, `ram_guardrail_not_aborted = True`. | Aprovado (`8/8` checks) |

---

## 4. Declaração Epistêmica Obrigatória sobre Checkpoints `step=0`

> **AVISO EPISTÊMICO E DE GOVERNANÇA (INVIOLÁVEL):**
> Os artefatos gravados em `10_CHECKPOINTS_RELEASES/staging/m2a_t4_run_v0.7.0.dev6/staging_checkpoints/` (`a_nano_subword/gen_00000000_b3ef409ab581` e `a_nano_byte/gen_00000000_3d97647197a6`) são **exclusivamente checkpoints sintéticos de inicialização aleatória (`step=0`)**, produzidos unicamente para validar o protocolo de gravação atômica, serialização `safetensors`, integridade criptográfica SHA-256 e contrato de retomada (`D-021`).
> - **NÃO são modelos linguisticamente treinados.**
> - **NÃO foram expostos a nenhum corpus linguístico real.**
> - **NÃO possuem competência semântica, gramatical ou factual.**
> - **NÃO podem ser promovidos** a `10_CHECKPOINTS_RELEASES/releases/` (promoção bloqueada até aprovação de `M6`).

---

## 5. Inventário de Integridade Criptográfica SHA-256 e Preservação de Baselines

### 5.1 Pacote Oficial `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev6/` (13 Arquivos)

- **Local:** `c:\Users\llipper.ink\Desktop\Thoth.ai\Thoth.ai\07_EXPERIMENTS\M2A_EVIDENCE_PACK_v0.7.0.dev6\`
- **Google Drive oficial:** `https://drive.google.com/drive/folders/1Q6YM6S0f0Cq6jZ0MdgdXCQkMobXKrpHM`

| Arquivo Relativo (`M2A_EVIDENCE_PACK_v0.7.0.dev6/`) | Tamanho (Bytes) | SHA-256 |
|---|---:|---|
| `thoth_ai_m2a_v0.7.0.dev6.zip` (`81` membros) | 204.995 | `DA04FB05DC3F3741EE648D6E60842E1C72182477E538C4FC9832A884A491AC50` |
| `M2A_SHA256_MANIFEST.md` | 20.214 | `8B5B6DFEFC6FD9883F5C839F28FF47E701DCBD3D04CCF9A7FF482359B341B67D` |
| `thoth_ai_m1-0.7.0.dev6-py3-none-any.whl` (`38/38` paridade ZIP) | 117.261 | `3C4965FC0407C619B517CF94CCFB62307FF525F5B7660C0ABF9FD2427F1E7CE7` |
| `THOTH_M2A_COLAB_T4_v0.1.ipynb` | 35.361 | `B5B9E7ED070F5B355226FA55A6D7FEDF8D84103BEA5552F9ABAA03D1593A5823` |
| `M2A_DEV6_F09_REPORT.md` | 7.247 | `CA7F167015A5AF12A116C3DB0D5350693669E3B4E73D36C9C76222B5C2353E6B` |
| `DEV5_VS_DEV6_FILE_COMPARISON.md` | 13.323 | `5F15C8B18BE5F2156EAC98E4204D14229E144DCDECD4862CEFF660AFD222A432` |
| `THIRD_PARTY_LICENSES_M2A.md` | 5.655 | `9B54CE342D9A8436E3CF0DFBD2053937F43E1D13EEAE96CB3D71D169DA5F4401` |
| `requirements-m2a-cpu-linux-py312.lock` | 804 | `EA5270BB180FD6EBE4238E07040745C0374B93F836344F13AD637F8817434EA4` |
| `requirements-m2a-cpu-windows-py315.lock` | 798 | `6A8E6546988062AA1CE8DE2E57E53B1EAFB76802DFDF78D5B3E54FE19E8901D6` |
| `regression_logs/M2A_DEV6_M1_REGRESSION_LINUX_PY312_NO_TORCH.log` | 13.984 | `389042C1DBC5226C1A2D3F11489E5C7F9FD993AE91990D814622A0E2489A9FBD` |
| `regression_logs/M2A_DEV6_PYTEST_LINUX_PY312.log` | 20.402 | `BD24ED841A5EDBC01DF6C07150314A943C2959D64968277C47C766FAB91437D9` |
| `regression_logs/M2A_DEV6_PYTEST_WINDOWS_PY315.log` | 41.418 | `C05D63B9A950030AB2987C9D7F99F186B9A1E26FF0A6C3B5A476A553857253D0` |
| `regression_logs/M2A_DEV6_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH_LOG.txt` | 3.692 | `34490DB8686054F882F524375C59C3772CB937DE00E9BCD966CEBF2B29D93172` |

### 5.2 Evidências da Execução Real na Tesla T4 (`m2a_t4_run_v0.7.0.dev6` — 25 Arquivos)

- **Google Drive staging:** `https://drive.google.com/drive/folders/1AqV8LFWutXGG5hInCqopciSEXcmcZPH4` (`10_CHECKPOINTS_RELEASES/staging/m2a_t4_run_v0.7.0.dev6/`)
- **Subpasta de checkpoints `step=0`:** `https://drive.google.com/drive/folders/1AT6ubqtULIX_8Ift-eioUtPgnV_1Xzk-`

| Artefato de Execução T4 (`m2a_t4_run_v0.7.0.dev6/`) | Tamanho (Bytes) | SHA-256 |
|---|---:|---|
| `T4_EXECUTION_SHA256_MANIFEST.json` | 3.159 | `A5404FFFFCDE5BE0E60E254314FBF31B955A22C66C7AD936A86B6FC922E92F23` |
| `DEV6_STAGING_COMPLETE_SHA256_MANIFEST.json` | 6.823 | `38202A01743E75ECEE15C1ECFC12343D28C05904EE418BF4A843905CA2D111DA` |
| `colab_env_freeze.txt` | 14.282 | `B098E669B66D119F95AF375B193A45D195704C91B0F5FA12E62D1F555973542F` |
| `colab_env_probe.json` | 2.588 | `71C7BA3EBF71C4EA234A472B7ED034C174A0B9CC5DD63550A39CEF4F330980EF` |
| `colab_licenses_audit.json` | 75.500 | `A5C90B4F222D9BCE3632418241D2996931282D5D1A803230FD5F92E586AC928C` |
| `colab_nvidia_smi.txt` | 1.689 | `8B8C7A20480DB2B4790D1590AE8108E1023D981F50556437A1F7DCC0E019A867` |
| `colab_pytest_full.log` | 24.254 | `460F99A383302369431F5C4D5C1EF0CB647D1258EB6F6AFD6849A461B2F62323` |
| `exp_n1_t4_a_nano_byte.json` | 2.729 | `C0042AC1D69445069429285F2F6E2930525233ADE81133C66AFDAAEA847A9043` |
| `exp_n1_t4_a_nano_subword.json` | 2.736 | `61CF58F511E94E7A2C487BADA234CB1A4A67F8EB6C54E307BBA91D111F737D0B` |
| `exp_n2_t4_a_nano_byte.json` | 2.917 | `506864638F395B357EEA38762C89F09F8E4B2B0AA2EA4B413C43535D151B66FF` |
| `exp_n2_t4_a_nano_subword.json` | 2.934 | `7B2D6E0D59DB4A994E3AB85AB9B3D74928F5E84183FE1E333C2E2E75F24F442B` |
| `exp_n6a_t4_a_nano_byte.json` | 2.444 | `CB0AB47870B9DBC80FF1DA57E43D1CD4CDD86837BD83E0914C5B1C23367A1C86` |
| `exp_n6a_t4_a_nano_byte_steps.jsonl` | 102.348 | `7874766976A639A8ED2F730F1329393F285E19B129437CCFE53CB7F2D5E5D708` |
| `exp_n6a_t4_a_nano_subword.json` | 2.445 | `F652728F81349847AC7C80FED28AF3DB264C5F62F10B5F5A6A21974B88FCFB8A` |
| `exp_n6a_t4_a_nano_subword_steps.jsonl` | 102.085 | `8521CFD53D4E3AF1E074A33BF93C3F9E1CB602779262190C155D198224AE54E5` |
| `exp_n7_t4_a_nano_byte.json` | 36.644 | `FF6DB6A29323C8BB81FC588A73C315D1B023BA412FA24ACA7FE3AD17E1F46036` |
| `exp_n7_t4_a_nano_subword.json` | 36.664 | `8A90F497BF164BC81052173393377F3DFFCDEE0D28A580FE5F8B1D2E142516C1` |
| `staging_checkpoints/a_nano_subword/LATEST_COMMIT.json` (`step=0` init) | 458 | `2EF54941BA0B8514D357E0C43B7C8ED1EDF19BB70E943A8C6073786F3D37CE4D` |
| `staging_checkpoints/a_nano_subword/gen_00000000_b3ef409ab581/model.safetensors` (`step=0` init) | 55.075.608 | `AD788C8B1907DB7ACD2D602B857CE0AA6C811A56E70BF9B09C8A9172AABE0ACC` |
| `staging_checkpoints/a_nano_subword/gen_00000000_b3ef409ab581/checkpoint_meta.json` | 3.533 | `BE3F3C0B8F92774A0891F8C100BFCD6428DF7C3A4B34300952E8117180A88B64` |
| `staging_checkpoints/a_nano_subword/gen_00000000_b3ef409ab581/generation_manifest.json` | 339 | `2C385DE67D60EBC3AA4BA206C1ADF9B6D27B631308DBF1DB3806EADAEC729703` |
| `staging_checkpoints/a_nano_byte/LATEST_COMMIT.json` (`step=0` init) | 458 | `8DC041EA03AC640CF3FEDF706A90303DFB5185CA714F2D4815E4FDBE9496CFC4` |
| `staging_checkpoints/a_nano_byte/gen_00000000_3d97647197a6/model.safetensors` (`step=0` init) | 42.892.056 | `E29AC6DC2A9A8CF7D1B79106CFFF624AE82B41CBE04584001DEE6F3BA502ABD0` |
| `staging_checkpoints/a_nano_byte/gen_00000000_3d97647197a6/checkpoint_meta.json` | 3.524 | `594F7962DC5C53B029B4CA79A83ED35029F59DB6FEAECD8E88E67CEFFA4A7B53` |
| `staging_checkpoints/a_nano_byte/gen_00000000_3d97647197a6/generation_manifest.json` | 339 | `1CFEC66CA102E8AC75BE617EE056FD606701CBDA98FE574734389DC86EAF707F` |

### 5.3 Baselines Históricos e Documento de Aceite Independente Preservados

| Artefato / Baseline Histórico | Localização / Referência | Integridade / Estado |
|---|---|---|
| `THOTH_M2A_FINAL_INDEPENDENT_ACCEPTANCE_DEV6.md` | Slot reservado em `11_DOCUMENTATION/` | **A ser depositado pelo responsável humano** *(não sintetizado pelo agente; preservar integralmente no recebimento)* |
| `M2A_EVIDENCE_PACK_v0.7.0.dev5/` | `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev5/` | ZIP `195.550 B` (`E434C519132520F6A12D13CC51D1C70C8206A49360746702A1DB1657CCB7F978`), Manifesto `20.673 B` (`D2DA212CACE44AB5324CAFF8F79806E546AE6B37FA27DE7E80D3A5971607DC24`) — **intacto** |
| `m2a_t4_run_v0.7.0.dev5_pre_n7/` | Drive `12VYdEhcvjMc2uPM-sejArRgQABEKUh28` | Evidência parcial T4 pré-interrupção `F-09` — **intacto** |
| `M2A_EVIDENCE_PACK_v0.7.0.dev4/` | `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/` | ZIP `183.311 B` (`2580F0E317433A7E546D25CE7755190C98E17772051182CE76917E16B94FB725`), Manifesto `19.707 B` (`16CCD940649C5EA9D65E8648A11249E0C6674B30CD333AF5C7A835A5B28D6E6A`) — **intacto** |
| `M1_2_EVIDENCE_PACK_v0.7.0-draft/`, `M1_1`, `M1` | `07_EXPERIMENTS/` + `11_DOCUMENTATION/THOTH_M1_TECHNICAL_CLOSURE_RECORD_v1.0.md` | Encerramento M1 (`17.638 B`, `E331A5EE5AF0B0F693D82F6FD0080AD920B93F88AB207131E21AA5F59CB80562`); M1.2 ZIP `120.034 B` (`D686280DA3414EC3B6EB5DBF52363CC4947E7325CB0880C291412DA02E4DDEC1`), M1.1 ZIP `108.357 B` (`D097BD36BC21AEF2190E32A1C8BCFD7B1F860CA7E8075FB8B382902B2C25715D`), M1 ZIP `83.951 B` (`8D9BAA9B8B64C45555EB4464EE0805DDB9D73C5D9347139A7D0E4B006840D5E4`) — **intactos** |
| `REV7.1` + `THOTH_REV7.1_FORMAL_INFERENCE_ADDENDUM.md` + `Ata M0` | `_WORKCOPY_MISSAO_01_REV7.1/`, `01_RESEARCH/`, `00_FOUNDATION/` | Adendo Formal `34.706 B` (`1BC0317D952CC6FF2778096A0F6D537136D0EA2C6FBFCAD848A5C586E55BF8BD`) e 11 arquivos REV7.1 — **intactos** |
| Planejamento M2-A (`v0.1-draft`, `v0.2-draft`, `CHANGELOG v0.2`) | `11_DOCUMENTATION/` | Todos os 3 documentos anteriores preservados sem alteração. |

---

## 6. Limitações Técnicas Conhecidas e Fronteiras de Escopo

1. **Dados exclusivamente sintéticos:** todos os experimentos `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7` utilizaram sequências sintéticas determinísticas (fluxo Markov controlado). Nenhuma generalização linguística, fluência em PT-BR ou desempenho em texto natural foi medido ou reivindicado.
2. **Gargalo de geração sintética em CPU durante `EXP-N7`:** no runtime Colab Pro com 2 vCPUs, a geração determinística em CPU do lote sintético Markov consumiu parcela dominante do tempo por passo (`~1,60–1,69 s/step`), resultando em MFU efetiva medida de `1,12%–1,36%` em FP16 no benchmark sintético. Esse achado é relevante para planejamento futuro de pipeline de dados (`M3`), mas não viola o aceite técnico de M2-A nem a validade das comparações `EFFICIENT_ATTENTION` vs. `MATH` e do guardrail de RAM (`F-09`).
3. **Protocolos neurais adiados para `M3`/`M4`:** `EXP-N3` (bateria de retomada pós-queda em treino real), `EXP-N4` (curva de perda em corpus real), `EXP-N5` (perplexidade), `EXP-N6b` (estabilidade prolongada em corpus real) e `EXP-N8` (comparação definitiva byte vs. subword em PT-BR) **não foram executados** e permanecem estritamente bloqueados pelo gate `D-008 + D-019 + D-020`.
4. **Arquitetura `A-Small` (~31,99 M):** permanece condicional ao piloto real em `M3`/`M4` e não foi construída em M2-A.
5. **Independência total do motor cognitivo (`M2-B`):** nenhuma camada cognitiva FDE/DAG foi alterada ou acoplada a `thoth_neural` / PyTorch durante M2-A; o diretório `03_COGNITIVE_ARCHITECTURE/` permanece limpo para a preparação e futura implementação autorizada de `M2-B`.

---

## 7. Transição Formal para a Preparação de M2-B

Com o encerramento técnico formal de **M2-A (`0.7.0.dev6`)**, o estado global do roadmap THOTH.ai passa a ser:

- **M0 (Governança e Arquitetura REV7.1 + Adendo Formal):** APROVADO E PRESERVADO.
- **M1 / M1.1 / M1.2 (`0.7.0.dev3` — Contratos `0.7.0-draft`, Memória Persistente, Segurança e Validador DAG):** ENCERRADO E APROVADO.
- **M2-A (`0.7.0.dev6` — Motor Neural Base Sintético em T4):** **ENCERRADO E APROVADO.**
- **M2-B (Motor Cognitivo Próprio — CPU Pura):** **EM PREPARAÇÃO DOCUMENTAL (MISSÃO 04)** — implementação bloqueada até validação independente do ChatGPT e autorização expressa do responsável.
- **M3–M6 (Corpus Real, Treinamento Linguístico, Integração M5, Releases M6):** **BLOQUEADOS** (`D-008 + D-019 + D-020`).
