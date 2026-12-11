# THOTH.ai — Relatório Técnico Focalizado `DEV8-B03-R` (`0.7.0.dev9`)

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M2-B` — Motor Cognitivo Próprio (Missão 05.2)  
**Baseline de origem imutável:** `0.7.0.dev8` (`thoth_ai_m2b_v0.7.0.dev8.zip`, SHA-256 `B8E81E01CD44D62C60D41FB78218C5F5EB2BCDDFF69A3FE69019B30460733BBB`)  
**Candidato corretivo:** `0.7.0.dev9` (Git HEAD `d80297d5324d9a7beafe91eb56537e539d60a75c`, origem `ae174bae6c765bb45497ee2be43ffdc6f3311c42`)  
**Versão contratual:** `0.7.0-draft` — **IMUTÁVEL**  
**Regime de execução:** CPU local, zero PyTorch no núcleo cognitivo, zero GPU, zero créditos Colab Pro.

---

## 1. Diagnóstico do Bloqueador Residual `DEV8-B03-R`

Na reauditoria independente do `0.7.0.dev8`, verificou-se que `_validate_snapshot_integrity()` em `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/entities.py` validava apenas que cada entidade *presente* nos 5 índices secundários apontava para o registro canônico correspondente nos mapas principais, mas **não enforçava completude, unicidade nem ordenação canônica**.

Consequentemente, sobre o baseline `0.7.0.dev8` não corrigido:

- `dataclasses.replace(snapshot, claims_by_prop={})` era aceito silenciosamente mesmo havendo claims ativos em `snapshot.claims`.
- `dataclasses.replace(snapshot, evidences_by_claim={})` era aceito silenciosamente mesmo havendo evidências ativas em `snapshot.evidences`.
- A duplicação de uma entidade válida dentro de um índice secundário (por exemplo `(c1, c2, c1)` ou `(e1, e1)`) era aceita silenciosamente.
- Um manipulador de snapshot em memória podia omitir uma evidência contraditória em `evidences_by_claim` ou um claim contraditório em `claims_by_prop`, ocultando contradições legítimas durante a consulta.

---

## 2. Estratégia Adotada e Correção Implementada

**Estratégia escolhida (fail-closed com reconstrução canônica independente):**

1. Criou-se a função determinística `_derive_canonical_indices(claims_map, evidences_map, justifications_map)` em `entities.py`, que deriva os 5 índices secundários canônicos a partir exclusivamente dos mapas principais (`claims`, `evidences`, `justifications`), ordenados deterministicamente pelo ID primário (`claim_id`, `evidence_id`, `justification_id`), sem chaves vazias e encapsulados em `MappingProxyType` / `tuple`.
2. `CognitiveGraphSnapshot.build()` passou a delegar a derivação dos 5 índices diretamente a `_derive_canonical_indices(...)`.
3. `_validate_snapshot_integrity(snap)` — executado incondicionalmente por `CognitiveGraphSnapshot.__post_init__()` tanto em `build()` quanto em construção direta `CognitiveGraphSnapshot(...)` e `dataclasses.replace(...)` — reconstrói independentemente os 5 índices canônicos esperados e exige igualdade exata contra os 5 índices atuais:
   - `claims_by_prop`
   - `evidences_by_claim`
   - `undercutters_by_evidence`
   - `undercutters_by_justification`
   - `justifications_by_target_prop`
4. Qualquer divergência — omissão de chave ou entidade, chave espúria vazia, duplicação de entidade, ordem não canônica ou objeto clonado não idêntico (`is not`) ao registro congelado do mapa principal — é rejeitada imediatamente em modo *fail-closed* com:
   - `THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`

### Distinção explícita de fronteira de segurança

Esta correção enforça a **integridade estrutural interna em memória** do `CognitiveGraphSnapshot` (equivalência exata entre os 5 índices secundários e os mapas principais). Ela **não substitui nem se confunde com a verificação criptográfica da origem e integridade das projeções persistidas** frente ao `event_log` encadeado por hash em SQLite, que continua sob responsabilidade exclusiva de `MemoryWritePolicyEngine.verify_integrity()` em `M1.2`.

---

## 3. Correção de Rastreabilidade Documental (§7 — Multiplicidade de Conflitos)

Registra-se explicitamente a correção de contagem documental relativa à matriz de multiplicidade de conflitos (`C-01`):

- **Dimensões:** `4` valores FDE (`T`, `F`, `N`, `B`) × `2` estados de quarentena (`NONE`, `UNVERIFIED_PROPOSAL`) × `9` estados de consistência de slot × `4` cardinalidades de `open_conflict_ids` (`{0, 1, 2, 5}`).
- **Contagem exata de combinações distintas:** **`4 × 2 × 9 × 4 = 288` combinações distintas**.
- Todas as `144` classes normativas originais da Tabela §4.4 permanecem integralmente cobertas (`288` inclui as `144` classes base com `|open_conflict_ids| in {0, 1}` e a extensão para múltiplos conflitos `(2, 5)`).
- Trata-se exclusivamente de correção de contagem documental, sem alteração matemática ou funcional; todos os relatórios originais do `0.7.0.dev8` permanecem intactos e sem sobrescrita.

---

## 4. Comandos de Reprodução Independente

```bash
# 1. Reprodução dos 16 testes corretivos DEV8-B03-R (IDX-01..IDX-15 + E2E)
pytest -vv --tb=short 03_COGNITIVE_ARCHITECTURE/tests/test_dev9_b03r_snapshot_indices.py

# 2. Suíte completa CPU sem PyTorch (M1.2 + M2-B + DEV8 + DEV9)
pytest -vv --tb=short 04_MEMORY/tests 09_INTEGRATION_RUNTIME/tests 03_COGNITIVE_ARCHITECTURE/tests

# 3. Suíte acumulada CPU com [neural] (M1.2 + M2-A + M2-B + DEV8 + DEV9)
pytest -vv --tb=short
```
