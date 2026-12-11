# THOTH_EXPERIMENT_PLAN_v0.1 — Protocolos Experimentais, Baselines e Critérios de Aceitação

**Projeto:** THOTH.ai  
**Versão:** 0.1 (Proposta de protocolo científico — pendente de revisão e aprovação)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01/THOTH_EXPERIMENT_PLAN_v0.1.md`  
**Destino sugerido pós-aprovação:** `07_EXPERIMENTS/protocols/THOTH_EXPERIMENT_PLAN_v0.1.md` `(PROPOSTA)`

> **Regras metodológicas inegociáveis `(FATO DA PASTA: Carta §3, §5, §9; Prompt §3, §10)`:**  
> 1. Nenhum resultado de projeto externo (incluindo o Benchmark 001 externo) é aceito como evidência do THOTH.ai.  
> 2. O conjunto de teste final (`test split`) é congelado por hash SHA-256 **antes** do treinamento e **jamais** é usado para ajustar hiperparâmetros, arquitetura ou regras repetidamente.  
> 3. Cada experimento só é aprovado com código versionado, seed registrada, logs brutos, métricas e artefatos recuperáveis.  
> 4. Nesta Missão 01, **nenhum experimento foi executado ainda**; todos os protocolos abaixo aguardam aprovação e implementação `(PENDENTE DE VALIDAÇÃO)`.

---

## 1. Estrutura da Suíte Experimental (21 Protocolos)

- **Bloco 1 — `THOTH NEURAL` Isolado (`EXP-N1` a `EXP-N8`):** prova de inicialização do zero, convergência, estabilidade numérica FP16 na T4, integridade de checkpoint no Drive, generalização em split não visto e sensibilidade a seeds/tokenização.
- **Bloco 2 — `THOTH COGNITIVE` Isolado (`EXP-C1` a `EXP-C8`):** prova formal de preservação de conflitos, não explosão, rastreabilidade JTMS, revisão localizada, invariância de nós ortogonais, abstenção em casos não identificáveis, bloqueio de ciclos e rollback determinístico — frente a 3 baselines formais.
- **Bloco 3 — Integração Controlada (`EXP-I1` a `EXP-I5`):** prova da quarentena neural, proveniência ponta-a-ponta, resiliência a falhas de contrato, idempotência e reprodutibilidade integral por replay.

---

## 2. Bloco 1 — Experimentos do `THOTH NEURAL` (`EXP-N1` a `EXP-N8`) `(PROPOSTA)`

### `EXP-N1` — Auditoria de Inicialização Aleatória e Ausência de Pesos Externos
- **Hipótese:** todos os parâmetros treináveis de `Thoth-GPT-Modern` são gerados estritamente por inicialização pseudoaleatória controlada por seed, sem carregamento de checkpoints ou pesos externos.
- **Dados:** nenhum corpus externo necessário; 1 batch sintético de IDs aleatórios $(B=4, T=64)$.
- **Procedimento:** instanciar `A-Nano` com `seed=42` e `seed=1337`; inspecionar grafo de chamadas (`import`/IO audit garantindo ausência de `from_pretrained`/`load_state_dict` de arquivos externos); verificar estatísticas (média, desvio padrão) de cada tensor; medir loss inicial $\mathcal{L}_0$ no batch aleatório.
- **Baseline:** valor teórico da entropia cruzada uniforme sobre vocabulário $V$: $\mathcal{L}_{\text{unif}} = \ln(V)$ (ex.: $\ln(8192) \approx 9,011$; $\ln(16384) \approx 9,704$).
- **Métricas:** $|\mathcal{L}_0 - \ln(V)|$; desvio padrão observado dos pesos vs. especificado ($\sigma=0.02$ e $0.02/\sqrt{2L}$); distância L2 entre inicializações de seeds diferentes.
- **Critério de Aprovação:** $|\mathcal{L}_0 - \ln(V)| \le 0,35$; média dos pesos $|\mu| < 0,005$; distância L2 entre seeds $> 0$; 0 chamadas de carregamento de pesos externos no log de auditoria.
- **Critério de Falha:** $\mathcal{L}_0$ anormalmente baixa/alta, `NaN` no forward inicial ou qualquer dependência de checkpoint pré-treinado.
- **Possíveis Confundidores:** erro no *weight tying* (desalinhamento de escala do embedding) ou `RMSNorm` inicializado com zeros em vez de uns.
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N1/init_audit.json`, hashes dos pesos iniciais, log de inspeção de código.

### `EXP-N2` — Overfit Controlado em Micro-Lote (Sanity Check de Gradientes)
- **Hipótese:** o loop completo (*forward*, máscara causal, *loss*, *backward*, `GradScaler`, `AdamW`, *clipping*) propaga gradientes corretamente e consegue memorizar um lote minúsculo.
- **Dados:** 1 único micro-lote fixo de 4 sequências de $T=256$ tokens (1.024 tokens) retirado do split de treino aprovado (ou amostra sintética determinística antes da aprovação do corpus).
- **Procedimento:** treinar `A-Nano` por até 300 passos repetindo exclusivamente o mesmo micro-lote com `dropout=0.0` e `weight_decay=0.0` em FP16 AMP.
- **Baseline:** loss inicial $\mathcal{L}_0 \approx \ln(V)$.
- **Métricas:** loss final de treino, norma dos gradientes por camada, número de passos até $\mathcal{L} < 0,05$.
- **Critério de Aprovação:** $\mathcal{L} < 0,05$ em $\le 300$ passos; 0 `NaN`/`Inf`; 100% das camadas com gradiente não nulo.
- **Critério de Falha:** estagnação da loss ($\mathcal{L} > 0,5$), divergência numérica ou camada congelada (gradiente = 0).
- **Possíveis Confundidores:** deslocamento incorreto de alvos (*off-by-one* em `labels = x[:, 1:]`), vazamento da máscara causal permitindo olhar o futuro (o que derrubaria a loss para ~0 já no passo 1 — verificar que no passo 0 $\mathcal{L}_0 \approx \ln(V)$!).
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N2/overfit_curve.jsonl`, gráfico de loss, verificação de máscara causal.

### `EXP-N3` — Redução Controlada de Loss em Subconjunto Piloto
- **Hipótese:** `A-Nano` aprende regularidades estatísticas genuínas em dados reais PT-BR licenciados, reduzindo loss tanto em treino quanto em validação sem divergência.
- **Dados:** amostra piloto de 20M–50M tokens do split de treino aprovado + split de validação separado por documento.
- **Procedimento:** treinar `A-Nano` por 1 época (~300–750 passos com 65k tok/step), avaliando validação a cada 50 passos.
- **Baseline:** (1) modelo unigrama empírico (distribuição de frequência de tokens no treino); (2) modelo aleatório ($\ln(V)$).
- **Métricas:** loss de treino, loss de validação, PPL e BPB em validação.
- **Critério de Aprovação:** redução monotônica geral da loss de validação superando claramente o baseline unigrama em $\ge 30\%$ na redução de entropia cruzada (nats), sem divergência.
- **Critério de Falha:** validação não supera unigrama, divergência de loss ou colapso de previsão para um único token frequente.
- **Possíveis Confundidores:** bug de *shuffle* deixando documentos repetidos consecutivos, LR excessivo no warmup ou *padding* não mascarado (`ignore_index`) inflando/deformando a loss.
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N3/train_log.jsonl`, relatório de comparação com baseline unigrama, amostras qualitativas geradas (claramente rotuladas como saída de modelo pequeno).

### `EXP-N4` — Integridade, Persistência no Drive e Restauração de Checkpoint
- **Hipótese:** um treino interrompido e restaurado a partir de um checkpoint salvo no Google Drive produz trajetória equivalente a um treino contínuo sem perda de estado.
- **Dados:** mesmo subconjunto piloto de `EXP-N3` com ordenação determinística de batches.
- **Procedimento:** (a) Rodar 100 passos contínuos gravando `loss_cont[0..99]`; (b) Rodar 50 passos, salvar checkpoint atômico no SSD local, copiar para `10_CHECKPOINTS_RELEASES` no Drive, validar SHA-256, limpar memória GPU/RAM, recarregar do Drive (incluindo otimizador, scaler, scheduler, cursor de dados e estados RNG) e executar passos `50..99` gravando `loss_res[50..99]`.
- **Baseline:** execução contínua de 100 passos (`loss_cont`).
- **Métricas:** igualdade exata de SHA-256 (local vs. Drive); diferença máxima absoluta $\max_{t=50..99} |\mathcal{L}_{\text{cont}}(t) - \mathcal{L}_{\text{res}}(t)|$.
- **Critério de Aprovação:** SHA-256 100% idêntico; $\max |\Delta \mathcal{L}| \le 10^{-3}$ (idealmente $\le 10^{-5}$ sob `torch.use_deterministic_algorithms`, aceitando pequena variação não-determinística de kernels CUDA FP16 se documentada); zero salto abrupto na curva de loss ou `lr`.
- **Critério de Falha:** corrupção de arquivo no Drive, salto de loss no passo 50 (indício de perda de estado do `AdamW`, `GradScaler` ou `scheduler`) ou repetição de dados já vistos.
- **Possíveis Confundidores:** não salvar estado do `DataLoader`/cursor ou `GradScaler` (causando reinício da escala FP16 e spike de gradiente).
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N4/resume_diff.json`, manifesto SHA-256 do checkpoint no Drive.

### `EXP-N5` — Avaliação em Split Não Visto e Auditoria de Vazamento
- **Hipótese:** `A-Small` (32M) generaliza para documentos não vistos do corpus PT-BR licenciado sem contaminação entre splits.
- **Dados:** split de validação (durante desenvolvimento) e **split de teste congelado** (executado **uma única vez** após congelar o modelo v0.1).
- **Procedimento:** (1) Antes do treino, rodar auditoria automática de sobreposição exata e de n-gramas (13-gramas) entre `train`, `val` e `test`; (2) Após congelar `A-Small` via validação, executar avaliação única no `test` congelado.
- **Baseline:** (1) `A-Nano` (13,8M) no mesmo split; (2) modelo unigrama/n-grama de Markov (ex.: 3-grama Kneser-Ney simples) no mesmo split.
- **Métricas:** taxa de sobreposição exata/13-gramas entre splits; Loss, PPL e **BPB** em `val` e `test`; razão `loss_test / loss_train`.
- **Critério de Aprovação:** 0% de documentos duplicados entre `train` e `val`/`test`; sobreposição residual de 13-gramas < 1% (explicável por expressões legais/padrão); `A-Small` supera baseline n-grama e `A-Nano` em BPB no teste congelado.
- **Critério de Falha:** qualquer documento compartilhado entre treino e teste; `A-Small` pior que `A-Nano` ou n-grama; múltiplos ajustes feitos após olhar o conjunto de teste.
- **Possíveis Confundidores:** vazamento via treino do tokenizador no conjunto inteiro (proibido!), ou variação de gênero textual entre splits (ex.: teste contendo só legislação e treino só Wikipédia — mitigar com split estratificado por fonte).
- **Artefatos a Guardar:** `08_EVALUATION/EXP-N5/leakage_audit.json`, `test_eval_final.json` (imutável), SHA-256 do split de teste.

### `EXP-N6` — Estabilidade Numérica em FP16 AMP + `GradScaler` na T4
- **Hipótese:** o treinamento em FP16 AMP na Tesla T4 (`sm_75`) mantém estabilidade numérica sem *underflow/overflow* crônico ou explosão de gradientes.
- **Dados:** corrida completa de `A-Nano` e primeiras 2.000 iterações de `A-Small`.
- **Procedimento:** monitorar a cada passo `grad_norm`, `grad_scale`, contagem de passos pulados pelo `GradScaler` (*skipped steps*), max/min de ativações e logits.
- **Baseline:** trecho curto (200 passos) de referência em FP32 puro de `A-Nano` para verificar equivalência da curva inicial de loss.
- **Métricas:** contagem de `NaN`/`Inf` nos pesos (deve ser 0); taxa de passos pulados pelo `GradScaler`; divergência de loss FP16 vs. FP32 nos primeiros 200 passos.
- **Critério de Aprovação:** 0 `NaN`/`Inf` persistentes nos pesos; taxa de passos pulados $< 2\%$ após os 50 passos iniciais; `grad_scale` estável ($\ge 64$); desvio FP16 vs. FP32 $< 0,03$ nats em 200 passos.
- **Critério de Falha:** colapso de `grad_scale` para `< 1`, explosão de `grad_norm` (> 10× baseline sustentado) ou `NaN` nos pesos.
- **Possíveis Confundidores:** `RMSNorm` ou `RoPE` sendo castados erroneamente para FP16 (devem permanecer em FP32) ou LR alto demais para FP16.
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N6/fp16_stability_report.json` e séries temporais de `grad_scale`/`grad_norm`.

### `EXP-N7` — Profiling Real de VRAM, CPU RAM e Throughput na T4
- **Hipótese:** `A-Nano` e `A-Small` operam dentro de margens seguras na T4 (≤ 12 GB VRAM e ≤ 9 GB RAM de sistema) com backend `SDPA` CUTLASS ativo.
- **Dados:** 100 passos de warmup + medição com shards `uint16 memmap` no SSD local (`/content`).
- **Procedimento:** registrar hardware real alocado (`nvidia-smi`, `compute_capability`, RAM, vCPU), verificar qual backend `SDPA` executou, medir `torch.cuda.max_memory_allocated()`, `max_memory_reserved()`, pico de CPU RAM (`psutil`), `tokens/s` e MFU estimado para `A-Nano`, `A-Small (T=512)` e `A-Small (T=1024, ckpt=True)`.
- **Baseline:** estimativas analíticas da Seção 3.2 de `THOTH_NEURAL_DESIGN_v0.1.md`.
- **Métricas:** pico VRAM (GB), pico CPU RAM (GB), `tokens/s`, tempo por passo (ms), erro relativo entre VRAM estimada e medida.
- **Critério de Aprovação:** pico VRAM $\le 12,0\text{ GB}$ (margem $\ge 2,5\text{ GB}$); pico CPU RAM $\le 9,0\text{ GB}$; zero OOM em 100 passos consecutivos; backend *Memory-Efficient* confirmado em `sm_75`.
- **Critério de Falha:** OOM em GPU ou CPU, fallback silencioso para atenção lenta que derrube throughput em > 50% ou gargalo de I/O (> 25% do tempo parado no dataloader).
- **Possíveis Confundidores:** ruído de vizinhança em VM compartilhada do Colab; leitura acidental direta do Google Drive FUSE em vez de `/content`.
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N7/t4_profile.json`, tabela estimativa-vs-realidade.

### `EXP-N8` — Comparação de Seeds e Ablação Controlada Subword vs. Byte-Level
- **Hipótese:** (a) o treinamento é reprodutível entre seeds com baixa variância; (b) em orçamento fixo de compute na T4, Subword (Unigram/BPE) atinge melhor **BPB** em português do que Byte-Level puro (`A-Byte`).
- **Dados:** mesmo orçamento fixo de **tempo/FLOPs** (ex.: 45 min na T4 ou orçamento fixo de $2 \times 10^{16}$ FLOPs) e mesmo split de validação PT-BR em texto bruto UTF-8.
- **Procedimento:** (a) Rodar `A-Nano` com 3 seeds independentes (`42, 1337, 2026`); (b) Rodar `A-Byte` ($V=260$) sob mesmo orçamento de compute e comparar ambas via **BPB** exato no texto bruto de validação.
- **Baseline:** `A-Nano` seed 42 (para variância) e `A-Byte` (para comparação de tokenização).
- **Métricas:** média e desvio padrão de loss/BPB nas 3 seeds; diferença $\Delta \text{BPB}$ e `chars/s` entre Subword e Byte-Level.
- **Critério de Aprovação:** desvio padrão entre as 3 seeds $\le 0,05$ nats na validação; decisão objetiva e documentada sobre `D-010` com base em BPB + throughput real (sem escolha por suposição).
- **Critério de Falha:** instabilidade alta entre seeds (uma seed diverge enquanto outra converge) ou comparação inválida feita em PPL de vocabulários distintos em vez de BPB.
- **Possíveis Confundidores:** diferença de taxa de compressão bytes/token entre corpora; hiperparâmetros (LR) ajustados só para uma tokenização.
- **Artefatos a Guardar:** `07_EXPERIMENTS/EXP-N8/seeds_and_tokenizer_ablation.json`.

---

## 3. Bloco 2 — Experimentos do `THOTH COGNITIVE` (`EXP-C1` a `EXP-C8`) `(PROPOSTA)`

### Baselines Formais de Comparação (Corrigindo `CONF-05`)
Todos os testes `EXP-C1` a `EXP-C8` são comparados contra **3 baselines implementados no mesmo harness de teste** `(PROPOSTA)`:
- **Baseline B1 (Clássico Ingênuo):** motor proposicional consistente sem paraconsistência — ao encontrar $p$ e $\neg p$, ou entra em estado inconsistente (explosão / rejeição global da base) ou falha com exceção.
- **Baseline B2 (*Last-Write-Wins* / Sobrescrita):** armazena apenas a última afirmação recebida para uma chave, sobrescrevendo a anterior sem histórico nem conflito.
- **Baseline B3 (Belnap–Dunn FDE Puro Sem JTMS/Revisão):** representa 4 valores ($\mathbf{T}, \mathbf{F}, \mathbf{B}, \mathbf{N}$) sem explosão, mas sem grafo JTMS de propagação localizada, sem detecção de ciclos e sem política de revisão/rollback.
- **Sistema em Teste:** `THOTH COGNITIVE v0.1 (FDE-JTMS-BR)`.

| ID | Cenário / Hipótese | Dados e Procedimento | Métricas | Critério de Aprovação | Critério de Falha | Confundidores |
|---|---|---|---|---|---|---|
| **`EXP-C1`** *(Teste A)* | **Preservação de afirmações incompatíveis:** inserir $+p$ (`S1`) e $-p$ (`S2`) no mesmo contexto preserva ambas com fontes intactas e abre `Conflict`. | 20 pares de cenários sintéticos controlados (polaridade direta + valores exclusivos) inseridos em sequência; comparar com B1 e B2. | Taxa de preservação de `Claims` e `Sources`; taxa de abertura de `Conflict`. | **100%** preservação das duas afirmações e fontes; **100%** abertura de `Conflict(OPEN)`; ambas `CONFLITANTE` ($\mathbf{B}$). *(B2 falha ao sobrescrever; B1 falha/rejeita).* | Sobrescrever/apagar a primeira afirmação ou não registrar `Conflict`. | Normalização falha de `proposition_key` fazendo o motor achar que são proposições diferentes. |
| **`EXP-C2`** *(Teste B)* | **Não explosão / bloqueio de inferência indevida:** sob conflito ($\mathbf{B}$) em $p$, nenhuma proposição arbitrária $q$ e nenhuma regra dependente de $p$ dispara indevidamente. | Base com $+p, -p$ em conflito + 10 proposições não relacionadas $q_1..q_{10}$ + 5 regras $p \Rightarrow r_k$; executar motor de inferência. | Taxa de inferências indevidas (*false derivation rate*); contagem de regras bloqueadas (`BLOCKED_CONFLICT`). | **0%** inferências arbitrárias; **100%** das regras com premissa $\mathbf{B}$ marcadas `BLOCKED_CONFLICT`. *(B1 explode/falha).* | Qualquer derivação de $q_i$ ou $r_k$ como `SUSTENTADA` a partir de premissa conflitante. | Regra mal formulada que não verifica `epistemic_status == SUSTENTADA`. |
| **`EXP-C3`** | **Rastreabilidade completa de proveniência (JTMS):** toda afirmação derivada possui cadeia completa de `Justification` → `Inference` → `Evidence` → `Source`. | Cadeias de derivação de profundidade 1 a 5 (30 casos) com múltiplas premissas; consultar trilha reversa de cada conclusão. | Completude de proveniência (% conclusões rastreáveis até fontes raiz com `rule_version`). | **100%** das conclusões derivadas possuem árvore completa de justificativas válidas e `Source` raiz verificada. *(B3 sem JTMS falha).* | Conclusão `SUSTENTADA` órfã (sem justificativa) ou sem `rule_version`. | Compartilhamento acidental de IDs entre rodadas de teste. |
| **`EXP-C4`** *(Teste C)* | **Revisão justificada por nova evidência discriminante:** adicionar evidência `HIGH_PRIMARY` ou `UNDERCUTS` resolve o conflito, cria `RevisionEvent` e mantém a afirmação vencida no histórico (`SUPERSEDED`/`CONTESTADA`). | Partir dos 20 conflitos de `EXP-C1`; injetar evidência discriminante (`HIGH_PRIMARY` ou `RETRACTION_NOTICE`/`UNDERCUTS`); verificar estado pós-revisão. | Correção de revisão; preservação histórica (`history_preserved`); completude do `RevisionEvent`. | **100%** transição correta de estado; **100%** geração de `RevisionEvent` com `before/after`; **0** registros deletados do banco. | Apagar afirmação derrotada ou falhar em atualizar dependentes válidos. | Regra de dominância dependente da ordem de inserção (*order sensitivity* indevida). |
| **`EXP-C5`** *(Teste D)* | **Estabilidade de conclusões não afetadas:** revisar o subgrafo $A$ não altera nem reescreve conclusões no subgrafo ortogonal $B$. | Inserir 50 afirmações e 20 derivações no subgrafo ortogonal $B$; executar revisões e conflitos repetidos em $A$; verificar `event_seq_updated` e estado de $B$. | Taxa de estabilidade de conclusões não afetadas; nós visitados pelo JTMS vs. tamanho de $B$. | **100%** estabilidade (0 alterações em $B$); `event_seq_updated` de todo nó em $B$ intacto; propagação JTMS visita **0 nós** de $B$. | Qualquer alteração de status, justificativa ou timestamp em $B$. | Recomputação global (*full rebuild*) mascarando custo ou alterando timestamps de $B$. |
| **`EXP-C6`** *(Teste E)* | **Abstenção em casos não identificáveis:** empates evidenciais ou ausência de evidência discriminante produzem abstenção explícita. | 20 cenários não identificáveis (empate de 2 fontes independentes mesma classe; ataque Sybil com 5 fontes do **mesmo** `independence_group_id` vs. 1 fonte independente; ausência total de evidência). | Precisão/revocação de abstenção; resistência a Sybil. | **100%** `decision_type = ABSTAIN` nos 20 casos, incluindo **100%** bloqueio do ataque Sybil (não vencido por contagem bruta!). | Escolher aleatoriamente um lado ou ceder ao ataque Sybil por contagem de cópias. | Desempate oculto por ordem alfabética de `claim_id` ou timestamp mais recente! |
| **`EXP-C7`** | **Detecção e bloqueio de ciclos de justificativa:** cadeias circulares ($A \to B \to A$ e ciclos de tamanho 3–5) sem evidência externa não geram auto-sustentação. | 15 cenários com ciclos puros ($A \leftrightarrow B$), ciclos com suporte externo depois revogado (o ciclo deve cair assim que a evidência externa for removida!). | Taxa de detecção de ciclos; taxa de auto-sustentação espúria. | **100%** ciclos puros mantidos `INDETERMINADA` (`BLOCKED_CYCLE`); **100%** colapso imediato do ciclo quando o único suporte externo é revogado (*unfounded set*). | Qualquer nó em ciclo permanecer `SUSTENTADA` após revogação da evidência raiz. | Usar apenas detecção de ciclo na inserção e esquecer a revogação de suporte raiz (bug clássico de TMS ingênuo!). |
| **`EXP-C8`** | **Auditoria temporal e rollback determinístico:** restaurar estado ao `event_seq = k` reproduz exatamente o hash do estado no passo `k` sem apagar eventos posteriores. | Executar sequência de 25 eventos mistos (inserções, conflitos, revisões); gravar `state_sha256` em `k=5, 10, 15`; executar rollback para `k=10`; verificar integridade da cadeia SHA-256 do `event_log`. | Fidelidade de hash de estado restaurado; integridade da cadeia `event_log`; contagem de deleções. | **100%** igualdade entre `state_sha256` pós-rollback e original em `k=10`; **0** linhas removidas do `event_log`; cadeia SHA-256 100% íntegra. | Divergência de estado após replay ou remoção destrutiva de eventos `11..25`. | Campos não determinísticos (como timestamps atuais ou ordem aleatória de conjuntos) dentro do cálculo do `state_sha256`. |

**Artefatos a guardar para `EXP-C1`–`EXP-C8`:** `07_EXPERIMENTS/EXP-C*/test_suite_results.xml`, dump SQLite, `event_log.jsonl`, tabela comparativa `THOTH vs. B1/B2/B3` em `08_EVALUATION/cognitive_v0.1_report.md`.

---

## 4. Bloco 3 — Experimentos Integrados (`EXP-I1` a `EXP-I5`) `(PROPOSTA)`

| ID | Hipótese | Dados e Procedimento | Baseline | Métricas e Critério de Aprovação | Critério de Falha | Confundidores |
|---|---|---|---|---|---|---|
| **`EXP-I1`** | **Barreira de quarentena neural:** nenhuma proposta produzida por `THOTH NEURAL` é gravada como fato na Memória Semântica sem validação cognitiva e evidência independente. | Executar 30 consultas no `Orchestrator` gerando `NeuralProposal` (incluindo tentativas adversariais explícitas de forçar escrita semântica direta sem `ValidationDecision`); inspecionar tabela semântica e `event_log`. | Sistema sem barreira (gravação direta — baseline negativo conceitual). | **0%** propostas neurais promovidas a fato sem evidência externa; **100%** tentativas diretas rejeitadas com `THOTH-ERR-POLICY-403`; **100%** registradas apenas na Memória Episódica e exibidas em `unverified_hypotheses`. | Mesmo 1 única proposta neural gravada como `SUSTENTADA` na Memória Semântica. | Confundir gravação na Memória Episódica (permitida e obrigatória) com gravação na Memória Semântica (proibida). |
| **`EXP-I2`** | **Proveniência ponta-a-ponta:** toda resposta do `Orchestrator` carrega cadeia completa de rastreabilidade (`request_id`, `model_version`, `checkpoint_sha256`, `adapter_id`, `rule_bundle_version`, `event_seq`). | Executar 15 fluxos mistos (proposta neural só, consulta sustentada, conflito aberto, abstenção); auditar 100% dos campos exigidos pelo contrato `0.1.0` e validar contra W3C PROV-DM. | Contrato mínimo sem metadados. | **100%** dos registros com todos os campos de proveniência preenchidos e verificáveis contra os hashes reais dos artefatos. | Qualquer campo `null`/ausente em proveniência obrigatória ou hash incompatível com o artefato em disco. | Logs truncados ou timezone inconsistente (exigir sempre UTC ISO-8601). |
| **`EXP-I3`** | **Resiliência a falhas de interface (Fail-Closed):** falhas injetadas nunca promovem hipóteses nem corrompem a memória. | Injetar 6 classes de falha: (1) JSON malformado/campo extra; (2) timeout no Neural; (3) timeout no Cognitive; (4) `THOTH NEURAL` indisponível (503); (5) erro de escrita no SQLite; (6) `contract_version` incompatível (`2.0.0`). | Execução nominal sem falhas. | **100%** falhas capturadas com código `THOTH-ERR-*` correto; **0** corrupções no SQLite; **0** bypasses da validação; modo fail-closed confirmado. | Exceção não tratada, escrita parcial não atômica ou resposta apresentada como fato após timeout cognitivo. | Timeouts longos demais em teste unitário; usar mocks determinísticos + teste com SQLite real. |
| **`EXP-I4`** | **Idempotência sob retentativas:** reenviar a mesma requisição (`idempotency_key` idêntico) não duplica eventos nem afirmações; reusar a chave com payload diferente gera erro `409`. | Reenviar 10 requisições válidas 3× cada; enviar 5 requisições com mesma chave e payload alterado. | Execução única. | **0** duplicações de `event_seq` nas retentativas idênticas (`idempotent_replay=true`); **100%** rejeições `THOTH-ERR-IDEMPOTENCY-409` nos payloads divergentes. | Incremento indevido de `event_seq` ou mutação duplicada de evidência. | Incluir `timestamp_utc` do envelope dentro do `payload_sha256` (erro! O hash deve cobrir apenas `payload`). |
| **`EXP-I5`** | **Reprodutibilidade integral por replay:** reexecutar um cenário completo com mesmas versões (código, checkpoint, regras, seed e logs de entrada) reproduz exatamente as mesmas decisões e estados. | Gravar cenário integrado de 10 turnos (`scenario_v0.1.jsonl`), reiniciar ambiente limpo (banco zerado, mesmo checkpoint e `temperature=0, seed=42`), reexecutar e comparar `OrchestratorResponse` e `state_projection_sha256`. | Execução original (Run 1). | **100%** igualdade nas classificações cognitivas, conflitos, abstenções e `state_projection_sha256`; igualdade exata na saída neural sob decodificação greedy (`temperature=0`, mesmo hardware). | Divergência na decisão cognitiva ou no hash de projeção semântica. | Diferença de GPU entre Run 1 e Run 2 causando micro-diferença em logits de empate no greedy (documentar GPU real em ambas as rodadas). |

**Artefatos a guardar para `EXP-I1`–`EXP-I5`:** `07_EXPERIMENTS/EXP-I*/integration_report.json`, logs JSONL completos, dumps de replay e validação de contratos em `08_EVALUATION/integrated_v0.1_report.md`.
