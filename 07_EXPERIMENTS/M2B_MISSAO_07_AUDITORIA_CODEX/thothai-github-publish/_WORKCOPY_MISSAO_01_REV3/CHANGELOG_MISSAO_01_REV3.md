# CHANGELOG_MISSAO_01_REV3 — Rastreabilidade Integral (Auditoria Independente da REV2 → Revisão REV3)

**Projeto:** THOTH.ai  
**Data:** 07/12/2026  
**Finalidade:** rastrear 1-para-1 todas as correções aplicadas na nova cópia de trabalho `_WORKCOPY_MISSAO_01_REV3/` em resposta à **Auditoria Independente da REV2 (ChatGPT, v0.1, 07/12/2026)**, preservando integralmente `_WORKCOPY_MISSAO_01/`, `_WORKCOPY_MISSAO_01_REV2/` e as 13 pastas oficiais.

---

## 1. Mapa de Versões e Integridade Preservada

- **Originais preservados sem modificação `(FATO DA PASTA)`:** 3 `.docx` no export local S0 (`00_FOUNDATION/`) / 3 Google Docs nativos no Drive S1 (`00_FOUNDATION/`), `01_RESEARCH/` (2 auditorias no Drive S1; vazia no export local S0), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas vazias no Drive S1), `_WORKCOPY_MISSAO_01/` (8 arquivos v0.1) e `_WORKCOPY_MISSAO_01_REV2/` (9 arquivos v0.2).
- **Zero código executável, zero JSON Schemas executáveis, zero datasets e zero treinamento** nesta etapa documental.

| Arquivo REV2 (Preservado Intacto em `_WORKCOPY_MISSAO_01_REV2/`) | Arquivo REV3 (em `_WORKCOPY_MISSAO_01_REV3/`) |
|---|---|
| `GEMINI_REVIEW_THOTH_v0.2.md` | `GEMINI_REVIEW_THOTH_v0.3.md` |
| `THOTH_TECHNICAL_SPEC_v0.3.md` | `THOTH_TECHNICAL_SPEC_v0.4.md` |
| `THOTH_NEURAL_DESIGN_v0.2.md` | `THOTH_NEURAL_DESIGN_v0.3.md` |
| `THOTH_COGNITIVE_DESIGN_v0.2.md` | `THOTH_COGNITIVE_DESIGN_v0.3.md` |
| `THOTH_INTERFACE_CONTRACTS_v0.2.md` | `THOTH_INTERFACE_CONTRACTS_v0.3.md` |
| `THOTH_EXPERIMENT_PLAN_v0.2.md` | `THOTH_EXPERIMENT_PLAN_v0.3.md` |
| `THOTH_DECISION_REGISTER_v0.2.md` | `THOTH_DECISION_REGISTER_v0.3.md` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.2.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.3.md` |
| `CHANGELOG_MISSAO_01_REV2.md` | `CHANGELOG_MISSAO_01_REV3.md` |

---

## 2. Matriz Completa de Resolução (`B1`–`B5`, `M1`–`M8`, Inventário e Governança)

| Código da Auditoria REV2 | Descrição do Problema | Documentos Atualizados em REV3 | Correção Aplicada e Justificativa |
|---|---|---|---|
| **Inventário & Proveniência (§2 e §6)** | Hashes `.docx` sem vínculo explícito ao export local vs. Google Docs nativos no Drive; contagem de 12 pastas vazias divergindo do Drive atual (`01_RESEARCH` contém auditorias). | `REVIEW v0.3`, `SPEC v0.4`, `DECISIONS v0.3`, `CHANGELOG REV3` | Separados explicitamente **Snapshot S0** (export local `.docx` em `07/12/2026 11:40`, 12 pastas vazias, origem exclusiva dos SHA-256 `.docx`) e **Snapshot S1** (Drive vivo em `07/12/2026 18:05`: 3 Google Docs em `00_FOUNDATION`, 2 auditorias em `01_RESEARCH`, **11 pastas oficiais vazias** `02_NEURAL_MODEL`–`12_BACKUPS`, quota verificada 5.120,0 GB). |
| **B1** | Localização ambígua de `raw_fde_value` em `Claim` vs. `proposition_key`. | `COGNITIVE v0.3`, `SPEC v0.4`, `CONTRACTS v0.3`, `EXPERIMENTS v0.3`, `DECISIONS v0.3` | Criada entidade canônica sem polaridade **`Proposition`** (chave `proposition_key`) como única detentora de `raw_fde_value in {T, F, B, N}`; `Claim` assinado mantém apenas `claim_support_status`; regras positivas exigem `(proposition_key, required_polarity)` e bloqueiam sob `B`. |
| **B2 & M4** | `ABSTAINED_UNIDENTIFIABLE` usado de forma ampla demais para conflito `B`, ausência `N` e empate. | `COGNITIVE v0.3`, `SPEC v0.4`, `CONTRACTS v0.3`, `EXPERIMENTS v0.3`, `DECISIONS v0.3` | Separados 3 códigos: **`ABSTAINED_UNRESOLVED_CONFLICT`** (`B`), **`ABSTAINED_INSUFFICIENT_EVIDENCE`** (`N`) e **`ABSTAINED_UNIDENTIFIABLE`** (exclusivo para modelo formal `M: H -> O` com `M(h1) == M(h2) == O_obs`); `EXP-C6` dividido em `EXP-C6a`, `EXP-C6b` e `EXP-C6c`. |
| **B3** | `UNDERCUTS` sem semântica de reativação nem delimitação de aninhamento. | `COGNITIVE v0.3`, `SPEC v0.4`, `CONTRACTS v0.3`, `EXPERIMENTS v0.3`, `DECISIONS v0.3` | Separado `intrinsic_status` de `effective_status` projetado do conjunto ativo `U(e)`; queda de todos os undercutters reativa o alvo salvo se `RETRACTED_BY_SOURCE`; `UNDERCUTS` aninhado sobre `UNDERCUTS` explicitamente proibido no v0.1 (`NESTED_UNDERCUT_UNSUPPORTED_IN_V01`, adiado para v0.2+); adicionados 4 testes em `EXP-C4b`. |
| **B4** | Semântica de conflito incompleta para tipos de dado, unidades, intervalos e sobreposição temporal parcial. | `COGNITIVE v0.3`, `CONTRACTS v0.3`, `EXPERIMENTS v0.3`, `ROADMAP v0.3` | Especificadas regras completas para `BOOLEAN`, `EXCLUSIVE_ENUM`, `NUMERIC_INTERVAL` (conversão SI, rejeição de dimensões incompatíveis, interseção não vazia vs. disjunta), `FREE_TEXT` conservador, `overlap_interval` em sobreposição temporal parcial e construção de `proposition_key`; coberto em `EXP-C1b`. |
| **B5** | União de `annulled_seq_range` falha em rollback aninhado ou rollback de rollback. | `COGNITIVE v0.3`, `SPEC v0.4`, `CONTRACTS v0.3`, `EXPERIMENTS v0.3`, `DECISIONS v0.3` | Substituída união de intervalos por **DAG imutável de ponteiro `parent_event_seq < event_seq`** com caminho ativo único `ActivePath(head_seq)` e política explícita `allow_cross_branch_restore`; adicionados testes de rollback aninhado, rollback de rollback e novos eventos em `EXP-C8a`. |
| **M1** | `EXP-N8` variava `T` e `B` e janela efetiva em bytes entre subword e byte. | `NEURAL v0.3`, `EXPERIMENTS v0.3`, `DECISIONS v0.3` | Equalizada a **janela efetiva em bytes UTF-8** (`T_sub` pareado com `T_byte = round(r * T_sub)`) e o **batch efetivo em bytes/passo**; classificado honestamente como **comparação controlada de sistemas de tokenização** (não ablação isolada pura). |
| **M2** | Cronograma contraditório em `EXP-N6` (sintético M2-A vs. piloto M3). | `NEURAL v0.3`, `EXPERIMENTS v0.3`, `ROADMAP v0.3` | Desdobrado em **`EXP-N6a`** (`M2-A` sintético, zero corpus real) e **`EXP-N6b`** (`M3` piloto real, bloqueado até `D-008` + `D-019`). |
| **M3** | Alegação forte de prova universal no `EXP-C5`. | `COGNITIVE v0.3`, `EXPERIMENTS v0.3`, `REVIEW v0.3` | Substituída por **"testando a completude no escopo modelado"**, distinguindo evidência finita/fuzzer de prova matemática universal. |
| **M5** | Linha `D-018` truncada na tabela do Registro de Decisões. | `DECISIONS v0.3` e **todos os 9 arquivos REV3** | Removidos todos os caracteres pipe de dentro de células de tabela Markdown e auditada contagem exata de colunas em 100% das tabelas de REV3. |
| **M6** | Contratos ainda são especificações textuais sem JSON Schemas executáveis. | `CONTRACTS v0.3`, `SPEC v0.4`, `ROADMAP v0.3`, `DECISIONS v0.3` | Declarado explicitamente que `0.3.0-draft` é especificação textual não congelada; congelamento só ocorre no Marco `M1` após criação dos JSON Schemas executáveis e testes produtor/consumidor. |
| **M7** | Fórmulas LaTeX truncadas na extração textual do Drive. | **Todos os 9 arquivos REV3** | Substituídas todas as expressões matemáticas em LaTeX por texto UTF-8/ASCII inequívoco e spans de código (`O(V + E)`, `raw_fde_value in {T, F, B, N}`, `BPB = ...`). |
| **M8** | `MFU` pedido em `EXP-N7` sem fórmula, pico de referência nem exclusões. | `NEURAL v0.3`, `EXPERIMENTS v0.3`, `DECISIONS v0.3` | Definida fórmula explícita de `MFU_approx` (`6ND`, termo de atenção separado, exclusões declaradas, pico `65,0 TFLOPS` FP16 / `8,1 TFLOPS` FP32), mantendo `tokens/s`, `ms/step`, VRAM e CPU RAM como métricas primárias. |

---

## 3. Pendências Mantidas (Sem Aprovação Automática)

- **Nova auditoria independente** sobre `_WORKCOPY_MISSAO_01_REV3/` (sincronizada no Google Drive).
- **Decisões `D-007` a `D-022` (inclusive `D-019` licenciamento e `D-008` corpus/LGPD):** todas **PENDENTES** de aprovação expressa do responsável pelo projeto.
- **Implementação (`M1` em diante):** bloqueada até aprovação pós-auditoria; nenhum código, JSON Schema executável, dataset, banco ou treinamento foi executado.
