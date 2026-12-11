# THOTH.ai — Relatório Técnico de Correção M2-A (`0.7.0.dev5`)

**Documento:** `M2A_DEV5_CORRECTION_REPORT.md`  
**Data:** 08/12/2026  
**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`, sem licença pública concedida)  
**Classificação formal:** **`CANDIDATO DEV5 PARA REAUDITORIA INDEPENDENTE`**  
**Versão técnica de destino:** `0.7.0.dev5`  
**Versão contratual vigente:** `0.7.0-draft` (**IMUTÁVEL** — sem congelamento automático, zero alterações nos 5 schemas)  
**Baseline de origem:** `0.7.0.dev4` (preservado integralmente em `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/`)  
**Baseline M1.2:** `0.7.0.dev3` (preservado integralmente byte-a-byte em `07_EXPERIMENTS/M1_2_EVIDENCE_PACK_v0.7.0-draft/` e replicado sem alterações nos 40 arquivos imutáveis de M1.2)

> **Aviso de governança:** Este relatório **não** declara aceite definitivo de M2-A. O pacote `0.7.0.dev5` é entregue exclusivamente como **`CANDIDATO DEV5 PARA REAUDITORIA INDEPENDENTE`** pelo auditor independente (ChatGPT). A execução definitiva da **Etapa C** em Google Colab Pro com GPU NVIDIA T4 (`sm_75`) permanece **bloqueada** até a aprovação formal da reauditoria independente de `dev5` e posterior autorização expressa do owner.

---

## 1. Resumo Executivo e Rastreabilidade Git

O patch corretivo `0.7.0.dev5` foi desenvolvido em workspace Git completamente isolado (`_M2A_DEV5_WORKSPACE/`), inicializado diretamente a partir da descompactação íntegra do pacote baseline `thoth_ai_m2a_v0.7.0.dev4.zip` (verificado previamente contra o SHA-256 oficial `2580F0E317433A7E546D25CE7755190C98E17772051182CE76917E16B94FB725`).

| Item | Valor Verificado |
| :--- | :--- |
| Workspace Git isolado | `_M2A_DEV5_WORKSPACE/` |
| Commit de origem (`dev4` baseline import, 78 arquivos) | `0d17f1857233be1f0b3f0bb4e7c8c88dee9533c1` |
| Commit final (`dev5` patch corretivo F-01 a F-08, 80 arquivos) | `c1d2a259f18129637b1be1cf2cbba4dad2915b37` |
| Diff resumido (`origin..final`) | `15 files changed, 1235 insertions(+), 209 deletions(-)` |
| Pacote ZIP gerado (`80` membros, determinístico) | `thoth_ai_m2a_v0.7.0.dev5.zip` (`195.550` bytes) |
| SHA-256 do ZIP `dev5` | `E434C519132520F6A12D13CC51D1C70C8206A49360746702A1DB1657CCB7F978` |
| Wheel canônica Linux (`py3-none-any`) | `thoth_ai_m1-0.7.0.dev5-py3-none-any.whl` (`113.249` bytes) |
| SHA-256 da wheel canônica `dev5` | `E23A116D68E703E78791C2DBE0997E1935C4589E2F471335D8B14D5397F3318D` |
| Integridade dos 40 arquivos imutáveis de M1.2 | `40/40` idênticos byte-a-byte ao baseline `M1.2` (`0.7.0.dev3`) |
| Sincronização com Google Drive nesta etapa | **NÃO EXECUTADA** (proibida pela ordem técnica) |

### 1.1 Lista completa de arquivos modificados e adicionados (`0d17f185..c1d2a259`)

| Status | Caminho no repositório (`_M2A_DEV5_WORKSPACE/`) | Finalidade |
| :--- | :--- | :--- |
| `M` | `02_NEURAL_MODEL/src/thoth_neural/__init__.py` | Bump de `__version__` para `0.7.0.dev5` (mantendo `__contract_version__ = "0.7.0-draft"`). |
| `A` | `02_NEURAL_MODEL/tests/test_m2a_dev5_regressions.py` | Nova suíte com 7 testes automatizados de regressão cobrindo `F-01`, `F-02`, `F-03`, `F-04`, `F-05`, `F-06` e `F-08` (incluindo execução real das funções das células do notebook Colab). |
| `M` | `02_NEURAL_MODEL/tests/test_synthetic_overfit.py` | **`F-07`**: adição do teste automatizado de overfit sintético para `A-Nano-Subword` preservando integralmente os 2 testes anteriores. |
| `M` | `06_TRAINING/configs/exp_n1.yaml` | Bump de `package_version` para `0.7.0.dev5` (`contract_version: 0.7.0-draft` preservado). |
| `M` | `06_TRAINING/configs/exp_n2.yaml` | Bump de `package_version` para `0.7.0.dev5` (`contract_version: 0.7.0-draft` preservado). |
| `M` | `06_TRAINING/configs/exp_n6a.yaml` | Bump de `package_version` para `0.7.0.dev5` e explicitação de `max_post_warmup_abs_loss_diff: 0.50` (`F-01`). |
| `M` | `06_TRAINING/configs/exp_n7.yaml` | Bump de `package_version` para `0.7.0.dev5` e explicitação dos requisitos de `F-02` e `F-08`. |
| `M` | `06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb` | **`F-03`**, **`F-04`**, **`F-05`**: verificação estrita externa de SHA-256 do manifesto/ZIP/membros, bloqueio de escrita automática no Drive com dupla confirmação, gravação de JSON bruto antes de interromper fail-closed em `EXP-N7` e portão agregado final. |
| `M` | `06_TRAINING/scripts/__init__.py` | Bump de `__version__` para `0.7.0.dev5`. |
| `M` | `06_TRAINING/scripts/profile_t4.py` | **`F-02`** e **`F-08`**: validação simultânea de GPU NVIDIA T4 + `sm_75` (`(7, 5)`), portão fail-closed de `EXP-N7` T4 exigindo `MATH` e `EFFICIENT_ATTENTION` disponíveis e aprovados em FP32 e FP16 com `status = "BLOCKED_BACKEND_UNAVAILABLE"` quando indisponível. |
| `M` | `06_TRAINING/scripts/train.py` | **`F-01`**: avaliação de `EXP-N6a` utilizando divergência absoluta `abs(loss_fp16 - loss_fp32)` para todo `step >= warmup_steps` com limite `<= 0.50` nats (rejeitando desvios positivos e negativos). |
| `M` | `README.md` | **`F-06`**: atualização completa para documentar o baseline `M1.2` preservado, o núcleo neural `M2-A` `0.7.0.dev5`, extra `[neural]`, comandos, testes, experimentos CPU vs T4 pendente e separação entre versão técnica e contratual. |
| `M` | `THIRD_PARTY_LICENSES_M2A.md` | Inventário de licenças atualizado para cobrir ambos os ambientes CPU `[neural]` (Windows `35` pacotes + Linux `34` pacotes), com `0` copyleft. |
| `M` | `pyproject.toml` | Bump de `version = "0.7.0.dev5"` e registro do marcador `m2a_dev5_regression` no pytest (sem alterar dependências nem pacotes M1.2). |
| `A` | `requirements-m2a-cpu-linux-py312.lock` | Lockfile completo em UTF-8 sem BOM do ambiente Linux x86_64 (`Ubuntu 24.04.5 LTS`, `Python 3.12.3`, `torch 2.15.0+cpu`, 34 pacotes). |

---

## 2. Matriz Completa de Resolução dos Achados (`F-01` a `F-08`)

| ID | Severidade Original | Achado na Reauditoria `dev4` | Correção Implementada em `0.7.0.dev5` | Arquivos / Símbolos | Evidência Automatizada (`142/142`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`F-01`** | Crítico / Bloqueante | `EXP-N6a` verificava `loss_fp16 - loss_fp32` com sinal em vez da divergência absoluta `abs(loss_fp16 - loss_fp32) <= 0.50` após o warmup, permitindo divergência negativa `> 0.50` passar indevidamente. | Implementada função pura testável `evaluate_exp_n6a_records()` em `train.py`. Calcula `abs_loss_diff = abs(loss_fp16 - loss_fp32)` para todo `step >= warmup_steps`, registra `signed_loss_diff` e `abs_loss_diff` no JSONL, apura `post_warmup_max_abs_diff` e exige `post_warmup_max_abs_diff <= 0.50` mantendo todos os demais critérios (0 NaN/Inf, `effective_update_ratio >= 0.85`, `max_consecutive_skipped <= 5`, grad norms finitas, paridade de dados). | `06_TRAINING/scripts/train.py` (`evaluate_exp_n6a_records`, `run_exp_n6a_t4`), `06_TRAINING/configs/exp_n6a.yaml` | `test_f01_exp_n6a_rejects_both_positive_and_negative_post_warmup_divergence` (testa divergência `+0.75` reprovada, `-0.75` reprovada, e `<= 0.50` aprovada). |
| **`F-02`** | Crítico / Bloqueante | `EXP-N7` T4 podia registrar `passed=True` apenas com `MATH` ou quando `EFFICIENT_ATTENTION` estivesse indisponível ou reprovasse na paridade. | Implementada `evaluate_exp_n7_t4_gate()` fail-closed em `profile_t4.py`. Em T4 real, exige **ambos** os backends `MATH` e `EFFICIENT_ATTENTION` disponíveis, janelas `fp32_math`, `fp16_amp_math` e `fp16_amp_efficient` executadas e aprovadas (`ram_safety`, `oom_events == 0`), paridade FP32 (`logits <= 1e-4`, `loss <= 1e-5`) e paridade FP16 (`logits <= 2e-2`, `loss <= 5e-3`). Se qualquer backend estiver indisponível, retorna explicitamente `status = "BLOCKED_BACKEND_UNAVAILABLE"`, `overall_passed = False`, `passed = False` e `blocking_reason` descritivo, sem fallback silencioso. CPU smoke continua restrito ao modo explícito de smoke CPU com `MATH`. | `06_TRAINING/scripts/profile_t4.py` (`evaluate_exp_n7_t4_gate`, `run_exp_n7_t4`), `06_TRAINING/configs/exp_n7.yaml` | `test_f02_exp_n7_t4_gate_blocks_unavailable_backend_and_parity_failures` (testa bloqueio por `EFFICIENT_ATTENTION` indisponível, reprovação de paridade FP32/FP16 e aprovação integral quando todos os critérios passam). |
| **`F-03`** | Crítico / Bloqueante | Notebook Colab não interrompia fail-closed quando `EXP-N7` falhava em uma variante e podia mascarar reprovação de uma variante pela aprovação de outra no fechamento. | No notebook `THOTH_M2A_COLAB_T4_v0.1.ipynb`, adicionadas funções explícitas `enforce_exp_n7_variant_gate()` (grava primeiro o JSON bruto de `EXP-N7` no disco local para rastreabilidade forense e em seguida aborta imediatamente com `RuntimeError` se `res.get("passed") is not True` ou `status != "PASSED"`) e `verify_all_t4_experiments_approved()` (portão agregado obrigatório antes de salvar checkpoints/manifesto final, exigindo aprovação simultânea de `A-Nano-Subword` e `A-Nano-Byte` em `EXP-N1`, `EXP-N2`, `EXP-N6a` e `EXP-N7`). | `06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb` (Células 12, 13, 14 e 15) | `test_f03_notebook_exp_n7_writes_raw_json_then_halts_and_enforces_aggregated_gate` (executa diretamente as funções extraídas do notebook real e comprova gravação do JSON bruto antes do `RuntimeError` e bloqueio no portão agregado quando uma variante falha). |
| **`F-04`** | Alto / Segurança Operacional | Notebook Colab copiava artefatos automaticamente para o Google Drive quando `DRIVE_MOUNTED=True`. | Gravação no Google Drive desabilitada por padrão (`ALLOW_DRIVE_WRITE = False`, `DRIVE_WRITE_CONFIRMATION_TOKEN = ""`), independente de `DRIVE_MOUNTED`. Adicionada função `should_write_to_drive(drive_mounted, allow_drive_write, confirmation_token)` exigindo simultaneamente `drive_mounted is True`, `allow_drive_write is True` e correspondência exata do token de dupla confirmação `"AUTORIZO_GRAVACAO_STAGING_DRIVE_M2A_DEV5"`. A célula final de exportação só grava no Drive quando essa verificação retorna `True`; caso contrário, mantém todos os artefatos exclusivamente em armazenamento local da sessão (`/content/thoth_m2a_outputs`). | `06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb` (Células 2 e 20) | `test_f04_notebook_drive_write_disabled_by_default_and_requires_dual_confirmation` (verifica defaults do notebook real e testa combinações negativas/positivas de `should_write_to_drive`). |
| **`F-05`** | Alto / Integridade | Notebook Colab verificava o ZIP usando valores lidos do próprio manifesto local sem âncora externa obrigatória de confiança, nem conferia CRC, conjunto exato de membros e hashes individuais de todos os membros internos. | Implementada `verify_m2a_package_strict()` na Célula 2 do notebook exigindo parâmetros externos obrigatórios não vazios `EXPECTED_MANIFEST_SHA256` e `EXPECTED_ZIP_SHA256` (falha imediatamente se vazios ou placeholders). Valida em ordem estrita: (1) SHA-256 do manifesto contra `EXPECTED_MANIFEST_SHA256` antes de fazer parse; (2) tamanho e SHA-256 do ZIP contra `EXPECTED_ZIP_SHA256` e contra a tabela do manifesto; (3) integridade CRC (`zipfile.testzip()`) de todos os membros; (4) ausência de entradas duplicadas no ZIP; (5) igualdade exata do conjunto de membros internos (rejeita arquivos faltantes ou extras não autorizados); (6) tamanho e SHA-256 individual de cada um dos 80 membros internos; (7) extração segura bloqueando path traversal (`..` / caminhos absolutos). | `06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb` (Célula 2) | `test_f05_notebook_strict_sha256_rejects_empty_tampered_missing_and_extra_files` + verificação ponta a ponta executada sobre o pacote real `M2A_EVIDENCE_PACK_v0.7.0.dev5/` (Seção 3 abaixo). |
| **`F-06`** | Médio / Documentação | `README.md` ainda descrevia o repositório como estando apenas em `M1.2` (`0.7.0.dev3`), sem refletir M2-A, módulos neurais, extra `[neural]`, testes e pendência da Etapa C. | `README.md` totalmente atualizado para documentar: escopo privado/proprietário (`D-019`), preservação integral do baseline `M1.2`, escopo de M2-A `0.7.0.dev5` (`A-Nano-Subword` e `A-Nano-Byte`), novos pacotes (`thoth_neural`, `06_TRAINING`), instalação com e sem `[neural]`, execução das suítes de testes (`142` testes com `[neural]`, `104` M1.2 sem PyTorch), separação explícita entre experimentos CPU já executados e validação GPU T4 (`EXP-N6a` / `EXP-N7`) pendente na Etapa C, e separação explícita entre versão técnica (`0.7.0.dev5`) e identificação contratual (`0.7.0-draft`). | `README.md` | `test_f06_readme_reflects_m2a_dev5_and_pending_t4_accurately` |
| **`F-07`** | Médio / Cobertura | `test_synthetic_overfit.py` executava teste automatizado de overfit sintético apenas para `A-Nano-Byte`, deixando `A-Nano-Subword` sem cobertura automatizada na suíte pytest. | Adicionado `test_exp_n2_synthetic_overfit_cpu_subword_meets_all_preregistered_criteria` em `02_NEURAL_MODEL/tests/test_synthetic_overfit.py` sob os mesmos critérios pré-registrados (`max_steps=300`, `final_loss <= 0.10`, redução `>= 95%`, acurácia `>= 99%`, `0 NaN/Inf`, saúde de gradientes nos passos 0 e 10, `prefix_conflict_count == 0`), mantendo intactos os dois testes anteriores. | `02_NEURAL_MODEL/tests/test_synthetic_overfit.py` | Executado e aprovado em Windows (`Py 3.15.1`) e Linux (`Py 3.12.3`) dentro da suíte completa `142 passed`. |
| **`F-08`** | Médio / Rigor de Hardware | Verificação de GPU em `profile_t4.py` aceitava apenas `capability == (7, 5)` (`sm_75`), permitindo outras GPUs Turing não-T4 (ex.: RTX 2080 Ti, Quadro RTX) passarem como se fossem T4. | Adicionadas funções `is_nvidia_t4_device_name()` e `validate_t4_sm75_requirement()` em `profile_t4.py` exigindo simultaneamente: `cuda_available == True`, nome genuíno de NVIDIA T4 (match por fronteira de palavra para `T4`, ex.: `Tesla T4`, `NVIDIA T4`, rejeitando substrings falsas ou outras placas Turing) **e** compute capability exata `(7, 5)` (`sm_75`). Integrada tanto em `probe_environment()` (campos `is_t4_name`, `is_sm75`) quanto no cabeçalho fail-closed de `run_exp_n6a_t4()` e `run_exp_n7_t4()` (e no notebook Colab), com logging explícito de diagnóstico. | `06_TRAINING/scripts/profile_t4.py` (`is_nvidia_t4_device_name`, `validate_t4_sm75_requirement`, `probe_environment`), `06_TRAINING/scripts/train.py`, `06_TRAINING/notebooks/THOTH_M2A_COLAB_T4_v0.1.ipynb` | `test_f08_t4_sm75_validation_accepts_only_genuine_nvidia_t4_with_7_5` (cobre todos os 4 cenários: T4+7.5 aceita; non-T4+7.5 rejeitada; T4+8.0 rejeitada; sem CUDA rejeitada). |

---

## 3. Instruções de Configuração Externa para o Notebook Colab (`F-04` e `F-05`)

Para impedir confiança circular (ler hashes esperados apenas de dentro de um manifesto não ancorado), a Célula 2 de `THOTH_M2A_COLAB_T4_v0.1.ipynb` é entregue com `EXPECTED_MANIFEST_SHA256 = ""`, `EXPECTED_ZIP_SHA256 = ""`, `ALLOW_DRIVE_WRITE = False` e `DRIVE_WRITE_CONFIRMATION_TOKEN = ""`.

Quando — e **somente quando** — a Etapa C for formalmente autorizada pelo owner após a reauditoria independente de `dev5`, o owner deverá preencher os dois hashes externos na Célula 2:

1. `EXPECTED_ZIP_SHA256`:
   `E434C519132520F6A12D13CC51D1C70C8206A49360746702A1DB1657CCB7F978`
2. `EXPECTED_MANIFEST_SHA256`:
   Informado separadamente no relatório final de entrega após o fechamento do arquivo `M2A_SHA256_MANIFEST.md` (não embutido neste documento para evitar dependência circular de hash).
3. `ALLOW_DRIVE_WRITE`:
   Manter `False` (recomendado — mantém todos os artefatos em `/content/thoth_m2a_outputs` para download manual auditado). Caso o owner deseje gravar em pasta de staging no Drive, deverá definir explicitamente `ALLOW_DRIVE_WRITE = True` **e** `DRIVE_WRITE_CONFIRMATION_TOKEN = "AUTORIZO_GRAVACAO_STAGING_DRIVE_M2A_DEV5"`.

> A função real `verify_m2a_package_strict()` da Célula 2 do notebook `dev5` foi validada ponta a ponta sobre o diretório real `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev5/` com os hashes finais reais do manifesto e do ZIP, confirmando aprovação íntegra de todos os 80 membros internos e rejeição imediata em cenários negativos.

---

## 4. Inventário de Dependências e Licenças Multiplataforma

Os arquivos abaixo foram gerados/atualizados e incluídos tanto no ZIP quanto no pacote de evidências:

- `requirements-m2a-cpu-windows-py315.lock`: 35 pacotes (`Python 3.15.1`, `torch 2.15.0+cpu`, `numpy 2.5.5`, `psutil 7.2.2`, `safetensors 0.8.0`, `pytest 9.2.0` + base M1.2).
- `requirements-m2a-cpu-linux-py312.lock`: 34 pacotes (`Ubuntu 24.04.5 LTS`, `glibc 2.39`, `Python 3.12.3`, `torch 2.15.0+cpu`, `numpy 2.5.5`, `psutil 7.2.2`, `safetensors 0.8.0`, `pytest 9.2.0` + base M1.2).
- `THIRD_PARTY_LICENSES_M2A.md`: auditoria consolidada direta + transitiva para ambos os ambientes.
- **Resultado copyleft:** **0 pacotes GPL / AGPL / LGPL** em Windows e em Linux. Compatibilidade integral com `D-019`.

---

## 5. Limitações Remanescentes e Transparência de Ambiente

1. **Ausência de GPU NVIDIA T4 local (Etapa C pendente):**
   - O ambiente local possui apenas CPU (sem GPU CUDA). Nenhuma métrica de GPU foi fabricada, estimada ou extrapolada.
   - `EXP-N6a` recusa execução sem CUDA real (`test_exp_n6a_refuses_cpu_emulation_without_real_cuda`) e exige NVIDIA T4 `sm_75` (`F-08`).
   - `EXP-N7` em CPU executa exclusivamente o smoke de pipeline com backend `MATH` forçado (registrando explicitamente a indisponibilidade de `EFFICIENT_ATTENTION` em CPU); o portão completo de `EXP-N7` T4 (`FP32` + `FP16 AMP` + paridade `MATH` vs `EFFICIENT_ATTENTION` + `VRAM` + `MFU_approx`) permanece **`PENDENTE (ETAPA C — GOOGLE COLAB PRO T4)`**.
2. **Transparência sobre os dois ambientes Linux x86_64 utilizados em WSL2:**
   - A distribuição WSL2 instalada no host (`nginxlab`) é `Alpine Linux 3.20.10` (`musl libc`, `Python 3.12.13`). Rodas oficiais `torch 2.15.0+cpu` para Linux são compiladas contra `glibc` e requerem o símbolo `pthread_attr_setaffinity_np`, inexistente em `musl` (mesmo com `gcompat`).
   - Para executar a suíte completa `142/142` com `torch 2.15.0+cpu` e os experimentos sintéticos CPU em Linux x86_64 real **sem gambiarras**, foi inicializado um chroot isolado oficial de **`Ubuntu 24.04.5 LTS`** (`glibc 2.39`, `Python 3.12.3`, tarball oficial validado por SHA-256), onde todos os `142` testes e os 6 experimentos CPU passaram com folga sob o guardrail estrito padrão de RAM (`3,701 GiB` total / `1,5 GiB` de reserva).
   - O build da wheel canônica `thoth_ai_m1-0.7.0.dev5-py3-none-any.whl` e a verificação da regressão M1.2 sem PyTorch (`104 passed` no checkout e `103 passed, 1 skipped` fora do checkout deletado) foram executados em **`Alpine Linux 3.20.10`** (`Python 3.12.13`, zero PyTorch), com cross-verificação adicional da mesma wheel exata em **Windows (`Python 3.15.1`, zero PyTorch)**.

---

## 6. Declaração de Preservação de Baselines e Bloqueios Ativos

- **Preservados sem qualquer modificação:** `M0`, `REV1`–`REV7.1`, `M1`, `M1.1`, `M1.2` (`0.7.0.dev3`), `11_DOCUMENTATION/`, `_M2A_WORKSPACE/`, `07_EXPERIMENTS/M2A_EVIDENCE_PACK_v0.7.0.dev4/` (`thoth_ai_m2a_v0.7.0.dev4.zip` e `M2A_SHA256_MANIFEST.md` verificados byte-a-byte no manifesto de integridade).
- **Diretórios oficiais na raiz preservados intactos:** nenhum arquivo foi promovido para `02_NEURAL_MODEL/`, `05_DATASETS/`, `06_TRAINING/` ou `releases/` da raiz do projeto.
- **Bloqueios estritamente mantidos:** `0.7.0-draft` sem congelamento automático, `REV8` não criado, zero corpus real, zero PII, zero pesos pré-treinados externos, zero APIs de IA externas, zero `A-Small`, zero treino em escala, zero `M2-B`, zero `M3`–`M6`, zero sincronização com Google Drive.
