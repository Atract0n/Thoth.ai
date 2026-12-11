# CHANGELOG_MISSAO_01_REV2 — Matriz de Rastreabilidade Completa (Parecer Independente v0.1 → Revisão v0.2)

**Projeto:** THOTH.ai  
**Data:** 07/12/2026  
**Finalidade:** registrar integralmente todas as alterações realizadas na nova cópia de trabalho `_WORKCOPY_MISSAO_01_REV2/`, suas justificativas técnicas e as pendências mantidas, em atendimento à Regra 8 do responsável e às Seções 4 a 13 do **Parecer de Validação Independente v0.1**.

---

## 1. Mapa de Arquivos (`_WORKCOPY_MISSAO_01/` → `_WORKCOPY_MISSAO_01_REV2/`)

> **Integridade preservada `(FATO DA PASTA)`:** todos os 3 `.docx` originais em `00_FOUNDATION/`, as 12 pastas oficiais vazias `01_RESEARCH/`–`12_BACKUPS/` e todos os 8 arquivos da proposta v0.1 em `_WORKCOPY_MISSAO_01/` permanecem **100% intactos e inalterados**. Nenhum código executável (`.py`/`.ipynb`), dataset ou treino foi criado/executado nesta etapa.

| Arquivo v0.1 (Preservado Intacto em `_WORKCOPY_MISSAO_01/`) | Arquivo Revisado (em `_WORKCOPY_MISSAO_01_REV2/`) | Motivo da Versão |
|---|---|---|
| `GEMINI_REVIEW_THOTH_v0.1.md` | `GEMINI_REVIEW_THOTH_v0.2.md` | Revisão pós-Parecer (seções 4–12) |
| `THOTH_TECHNICAL_SPEC_v0.2.md` | `THOTH_TECHNICAL_SPEC_v0.3.md` | Incrementada para `v0.3` para evitar colisão de nome/hash com `v0.2` da primeira rodada |
| `THOTH_NEURAL_DESIGN_v0.1.md` | `THOTH_NEURAL_DESIGN_v0.2.md` | Correções T4/SDPA, remoção de MFU/horas/Chinchilla rígido, ablação mesmo backbone, bloqueio jurídico de corpus |
| `THOTH_COGNITIVE_DESIGN_v0.1.md` | `THOTH_COGNITIVE_DESIGN_v0.2.md` | Separação FDE/preferência/quarentena, `UNDERCUTS` com alvo, recorte positivo `M2-B`, WAL backup, rollback formal, LGPD episódica |
| `THOTH_INTERFACE_CONTRACTS_v0.1.md` | `THOTH_INTERFACE_CONTRACTS_v0.2.md` | Contratos `0.2.0-draft`: placeholders, `UNDERCUTS` alvo, SemVer/`extensions`, autenticação na `MemoryWritePolicy`, Adaptador separado |
| `THOTH_EXPERIMENT_PLAN_v0.1.md` | `THOTH_EXPERIMENT_PLAN_v0.2.md` | Critérios calibrados, baselines `B1a/B1b/B2/B3`, `EXP-C9` (*property-based*), `EXP-C8b` (WAL), `EXP-N8` mesmo backbone, `EXP-I5a`/`EXP-I5b` |
| `THOTH_DECISION_REGISTER_v0.1.md` | `THOTH_DECISION_REGISTER_v0.2.md` | Matriz do Parecer incorporada; `D-007`–`D-022` (inclusive `D-019`) mantidas **PENDENTES** |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.1.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.2.md` | Sequência `M0`–`M6` alinhada às Seções 11 e 13; `thoth_adapter` separado; zero código implementado |
| *(Novo arquivo de índice)* | `CHANGELOG_MISSAO_01_REV2.md` | Rastreabilidade completa de todas as correções exigidas pelo Parecer |

---

## 2. Rastreabilidade 1-para-1 Contra as Seções 4 a 13 do Parecer Independente

| Seção do Parecer | Ponto Crítico / Bloqueador | Documentos Atualizados em `_WORKCOPY_MISSAO_01_REV2/` | Resolução Aplicada |
|---|---|---|---|
| **§4.1** | Mistura de semântica FDE (`B`) com política de preferência/revisão; `NAO_VERIFICADA` como 5º valor implícito | `COGNITIVE v0.2`, `SPEC v0.3`, `CONTRACTS v0.2`, `DECISIONS v0.2` | Campos separados `raw_fde_value ∈ {T,F,B,N}`, `evidence_state`, `quarantine_state ∈ {NONE, UNVERIFIED_PROPOSAL}`, `preferred_hypothesis` (`null` em v0.1), `decision_status`, `revision_event_id`. Preferência nunca apaga `B`. |
| **§4.2 & §8.2** | `UNDERCUTS` sem `target_evidence_id` / `target_justification_id` | `COGNITIVE v0.2`, `CONTRACTS v0.2`, `EXPERIMENTS v0.2`, `DECISIONS v0.2` | Adicionados ambos os campos em `Evidence` com regras normativas de validação, exemplo JSON (`ev-E5` atacando `ev-E2`) e testes positivo/negativo em `EXP-C4`. |
| **§4.3** | `ABSTAINED_UNIDENTIFIABLE` usado como status de `Conflict` | `COGNITIVE v0.2`, `CONTRACTS v0.2`, `EXPERIMENTS v0.2`, `DECISIONS v0.2` | `Conflict.status` restrito a `OPEN \| RESOLVED_BY_INVALIDATION`; abstenção movida exclusivamente para `QueryDecision.decision_status = ABSTAINED_UNIDENTIFIABLE`. |
| **§4.4** | Regra `R1` com `OUT-premises` violando Mundo Aberto (`N` ≠ falso) | `COGNITIVE v0.2`, `SPEC v0.3`, `ROADMAP v0.2`, `DECISIONS v0.2` | Núcleo mínimo `M2-B` restrito a **regras estritamente positivas explícitas**; regras derrotáveis (`OUT`) adiadas para `v0.2` formal. |
| **§4.5 & §4.7** | Equiparação indevida entre JTMS, Dung e $O(V+E)$; risco de apresentar `FDE-JTMS-BR` como nova lógica | `COGNITIVE v0.2`, `REVIEW v0.2`, `SPEC v0.3`, `DECISIONS v0.2` | Explicitado que trata-se de composição de engenharia de técnicas conhecidas; especificado algoritmo positivo de ponto fixo ($O(|V|+|E|)$ restrito **apenas** às regras positivas de v0.1); Dung/AGM adiados para `v0.2`. |
| **§4.6** | Estabilidade de nós ortogonais declarada como garantia matemática geral | `COGNITIVE v0.2`, `EXPERIMENTS v0.2`, `REVIEW v0.2` | Reformulada como **propriedade condicional testável** dependente da completude do grafo (incluindo arestas `Source → Evidence → Claim` e `EXCLUSIVE_ENUM`), testada em `EXP-C5`. |
| **§5.1** | Contagem de parâmetros sem teste automatizado em código | `NEURAL v0.2`, `EXPERIMENTS v0.2`, `ROADMAP v0.2` | Marcada como cálculo analítico pendente de `test_param_counts()` em `M2-A` / `EXP-N1`. |
| **§5.3 & §5.4** | `SDPA` CUTLASS presumido; overhead `1,20 GB`, MFU `20–35%` e `0,3–2,8 h` sem medição | `NEURAL v0.2`, `SPEC v0.3`, `EXPERIMENTS v0.2`, `REVIEW v0.2` | Removidas estimativas de MFU/horas como prazo; `1,20 GB` rotulado como hipótese; exigido teste forçado de `SDPA` e profiling de 100–500 passos validado em 2ª duração (`EXP-N7`). |
| **§5.5** | Regra Chinchilla ($20N$) fora da faixa calibrada (70M–16B) | `NEURAL v0.2`, `REVIEW v0.2`, `DECISIONS v0.2` | Rebaixada a referência informal de ordem de grandeza; orçamento definido por piloto real de 1M–5M tokens (`M3`). |
| **§5.6** | Ablação de tokenização confundia backbones (`13,77M` vs. `23,73M`) | `NEURAL v0.2`, `EXPERIMENTS v0.2`, `DECISIONS v0.2` | Corrigido `EXP-N8` para comparar **mesmo backbone** (`A-Nano-Subword 13,77M` vs. `A-Nano-Byte 10,72M`, ambos `10.621.824` não-emb) com reporte completo de BPB, `bytes/s`, `tokens/s`, parâmetros e FLOPs. |
| **§5.7** | Critérios numéricos arbitrários em `EXP-N1..N8` | `EXPERIMENTS v0.2`, `SPEC v0.3`, `DECISIONS v0.2` | Removidos `±0,35`, `<0,05 em 300 passos`, monotonicidade estrita de validação, `grad_scale >= 64` e `13-gram < 1%`; substituídos por invariantes e faixas calibradas em piloto. |
| **§5.8** | Replay neural e cognitivo misturados em `EXP-I5` | `EXPERIMENTS v0.2`, `SPEC v0.3`, `ROADMAP v0.2` | Desmembrado em **`EXP-I5a` (Replay Cognitivo Determinístico)** e **`EXP-I5b` (Reprodução Neural em Hardware Registrado)**. |
| **§6.1–§6.5** | Licenças de dados (`ODC-By`, Carolina `CC BY-NC-SA`, Wikipédia `CC BY-SA`, SciELO por artigo, Lei 9.610/98 vs. LGPD) | `NEURAL v0.2`, `REVIEW v0.2`, `DECISIONS v0.2`, `SPEC v0.3` | Bloqueio total de download até `D-008` + `D-019` + manifesto por item; incluído aviso de que não constitui aconselhamento jurídico. |
| **§7** | Backup SQLite WAL, Drive FUSE, limites SHA-256, semântica de rollback com eventos futuros, privacidade episódica LGPD | `COGNITIVE v0.2`, `SPEC v0.3`, `CONTRACTS v0.2`, `EXPERIMENTS v0.2`, `DECISIONS v0.2` | SQLite ativo apenas local; backup via `Connection.backup()`/`wal_checkpoint(TRUNCATE)` + teste real (`EXP-C8b`); limites SHA-256 declarados; rollback por `annulled_seq_range`/`epoch_id`; bloqueio de conversas reais na Memória Episódica sem política LGPD. |
| **§8.1** | Hashes reais de vazio/`"test"` como exemplos | `CONTRACTS v0.2` | Substituídos 100% por placeholders explicitamente inválidos (`<*_SHA256_PLACEHOLDER>`). |
| **§8.3** | Conflito SemVer `MINOR` vs. `additionalProperties: false` | `CONTRACTS v0.2`, `EXPERIMENTS v0.2` | Adotada negociação explícita por versão de schema + objeto `extensions` versionado + teste automatizado produtor/consumidor de versões distintas (`EXP-I3`). |
| **§8.4** | Confiança em `actor`/`validation_decision_id` não autenticados | `CONTRACTS v0.2`, `SPEC v0.3`, `EXPERIMENTS v0.2` | Exigida autenticação do chamador + `decision_attestation` (HMAC/verificação direta no store do Cognitive) + erro `THOTH-ERR-AUTH-401` testado em `EXP-I1`. |
| **§8.5** | Adaptador acoplado ao contrato do `THOTH NEURAL` | `CONTRACTS v0.2`, `NEURAL v0.2`, `SPEC v0.3`, `ROADMAP v0.2`, `DECISIONS v0.2` | Extraído para componente e contrato independentes `thoth.adapter@0.2.0` (`AdapterRequest` / `AdapterExtractionResult`). |
| **§9** | Baselines espantalho (`B1`), falta de *property-based testing*, separação de ciclos em `EXP-C7` | `EXPERIMENTS v0.2`, `REVIEW v0.2`, `ROADMAP v0.2` | Desdobrado `B1a` (rejeição) e `B1b` (explosão); adicionado `EXP-C9` (*Hypothesis*); `EXP-C7` separado em `C7a` (positivos), `C7b` (revogação raiz) e `C7c` (negativos adiados v0.2). |
| **§10–§13** | Matriz de decisão, sequência enxuta `M0`–`M6`, não promover `D-007..D-022` nem implementar código | `DECISIONS v0.2`, `ROADMAP v0.2`, `REVIEW v0.2` | Todas as decisões `D-007`–`D-022` (inclusive `D-019`) mantidas **PENDENTES**; zero código/datasets; aguardando nova auditoria independente. |

---

## 3. Pendências Explicitamente Mantidas (Sem Aprovação Automática)

- **Governança:** `D-007` a `D-022` (com destaque bloqueante para **`D-019` licenciamento** e **`D-008` corpus/LGPD**).
- **Auditoria:** submissão de `_WORKCOPY_MISSAO_01_REV2/` a uma nova auditoria independente antes de qualquer implementação.
- **Verificações empíricas bloqueadas até pós-aprovação (`M1`–`M3`):** quota real de 5 TB no Drive, contagem de parâmetros em código (`test_param_counts`), elegibilidade real de `PyTorch SDPA` na T4, VRAM/RAM/throughput medidos na T4, restauração real de backup SQLite WAL no Colab e conformidade LGPD da Memória Episódica.
