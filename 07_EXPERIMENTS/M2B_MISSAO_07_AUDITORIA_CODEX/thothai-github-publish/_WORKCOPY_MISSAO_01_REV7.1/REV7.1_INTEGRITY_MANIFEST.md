# REV7.1_INTEGRITY_MANIFEST — Snapshot S5 do Drive, Inventário SHA-256, Relatório de Diferenças (`REV7` → `REV7.1`) e Governança

**Projeto:** THOTH.ai  
**Versão:** Revisão cirúrgica **REV7.1** *(preparação **exclusivamente local** em `_WORKCOPY_MISSAO_01_REV7.1/`; contratos mantidos em **`0.7.0-draft`** não congelados)*  
**Estado de Sincronização:** **NÃO sincronizado com o Google Drive** — zero operações de escrita executadas no Drive durante a Missão REV7.1 (aguardando autorização expressa conforme §10 da missão)  
**Data:** 07/12/2026  
**Localização na cópia de trabalho:** `_WORKCOPY_MISSAO_01_REV7.1/REV7.1_INTEGRITY_MANIFEST.md`

> **Nota Criptográfica Obrigatória:** por impossibilidade matemática de auto-referência em função hash (SHA-256), este manifesto registra os tamanhos em bytes, contagens de linhas e hashes SHA-256 integrais dos **10 demais arquivos** de `_WORKCOPY_MISSAO_01_REV7.1/` (verificados sobre os arquivos finais em disco). O SHA-256 próprio de `REV7.1_INTEGRITY_MANIFEST.md` é calculado externamente após sua gravação e reportado no relatório final de entrega.

---

## 1. Snapshot S5 do Google Drive (Preservando S0 e S4 — `REV7.1-N5`) `(FATO DA PASTA)`

### 1.1 Histórico Preservado (`S0` e `S4`)
- **Snapshot S0 (Export local `.docx`, `07/12/2026 11:40 -03:00`):** `00_FOUNDATION/` com 3 arquivos fundadores intactos (hashes na Seção 4).
- **Snapshot S4 (Google Drive pré-envio REV7, `07/12/2026 20:19 -03:00`, via `gdrive readonly tree 1BPPeQhXAj94EkJKLAEACYxXHb1GMU9_a` — preservado como marco histórico anterior à sincronização da REV7):** registrou `00_FOUNDATION/` (3 Docs), `01_RESEARCH/` (6 auditorias/pareceres), `02_NEURAL_MODEL/`–`12_BACKUPS/` (11 pastas oficiais vazias), REV1 (8 arq.) e REV2–REV6 (9 arq. cada), antes do upload de `_WORKCOPY_MISSAO_01_REV7/`.

### 1.2 Snapshot S5 (Verificação Somente Leitura Pós-Sincronização da REV7 no Google Drive)
- **Timestamp efetivo da consulta somente leitura S5:** **`2026-12-07T20:43:15-03:00` (`2026-12-07T23:43:15Z`)**.
- **Comandos executados (100% somente leitura; zero `gdrive mutate`):**
  - `gdrive readonly ls 1mvO_8y8Xesu185i4H4v_dQ77DMx5gi2t --json` (pasta `_WORKCOPY_MISSAO_01_REV7/` no Drive)
  - `gdrive readonly ls 1ZEuW3CZb9XQJpq2gacfcyux6NPsbYwbO` (pasta `01_RESEARCH/` no Drive — 6 itens inalterados)
- **Separação metodológica de evidências:**
  - **Metadados verificados em `2026-12-07T23:43:15Z` (S5):** presença exata dos 9 arquivos `text/markdown`, IDs do Drive, tamanhos exatos em bytes e timestamps `modifiedTime` (`2026-12-07T23:28:11.195Z` a `2026-12-07T23:28:33.436Z`).
  - **Hashes SHA-256 verificados em `2026-12-07T23:28:46Z`–`23:29:36Z`:** verificação byte-a-byte executada por re-download integral dos 9 arquivos imediatamente após o upload da REV7, confirmando `9/9` SHA-256 idênticos aos arquivos locais de `_WORKCOPY_MISSAO_01_REV7/`. Como `modifiedTime` e `size` em S5 (`23:43:15Z`) são idênticos aos do instante de upload (`23:28:11Z`–`23:28:33Z`), confirma-se ausência de alteração posterior no Drive sem re-download redundante às `23:43:15Z`.

| Arquivo em `_WORKCOPY_MISSAO_01_REV7/` (Drive S5) | Drive ID | `modifiedTime` (S5 `23:43:15Z`) | Bytes (S5) | SHA-256 Integral (Re-download `23:28–23:29Z` = Local REV7) |
|---|---|---|---:|---|
| `CHANGELOG_MISSAO_01_REV7.md` | `1cFjLzDHceW-qusPcMDX2UDXljwcrxGOT` | `2026-12-07T23:28:11.195Z` | 9.611 | `4C73A018E37CEACA28AFCD29F6495400682D67C1FB954C5D14C22F92FB9D8DE8` |
| `GEMINI_REVIEW_THOTH_v0.7.md` | `1KiPpThBFnuM4jtx8cSBZ_P1BHut4CRuP` | `2026-12-07T23:28:13.750Z` | 9.699 | `5902C72B075A00C6FA33BAAC89C788196254403D555B66626B14C065F5A5E3DC` |
| `THOTH_COGNITIVE_DESIGN_v0.7.md` | `1-ljBH0FegCr9OYHGuzsSuTEm6YZofNdc` | `2026-12-07T23:28:16.514Z` | 41.246 | `D8BFF7E9A2A6A6A52FEDDC593680F171D7A454C24BFE1E84E871DA50CB228EA3` |
| `THOTH_DECISION_REGISTER_v0.7.md` | `1NxChCh0sD8Pg-tIf5os2vQOLE-9ZBIIS` | `2026-12-07T23:28:20.587Z` | 11.137 | `7A02B1C014F3CBB22FE28D0D96A8D4A3DCC3E2DACD38195F2FAE7CA69D982F1A` |
| `THOTH_EXPERIMENT_PLAN_v0.7.md` | `1o8-9lfnNID289EKsiXUIEOWR4qW_24dR` | `2026-12-07T23:28:23.288Z` | 21.447 | `37829DE33593EB3CCBB76AA26FB6AD87CE2E081D7ED49F70F2DE160F415231D9` |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | `1FtCDk0mhjzUcpR62o0GOw3LXs2Qlx0V-` | `2026-12-07T23:28:26.016Z` | 12.563 | `86E8AC12D2008C2DC09F0EFF77B2657410504F773AC995152826CC4FA95BF6E5` |
| `THOTH_INTERFACE_CONTRACTS_v0.7.md` | `1D2WDPrhm9uSfbi52wODq4i8fdwT9297R` | `2026-12-07T23:28:28.533Z` | 28.053 | `851D45C08275B0D9EBFDBE13AE16C17FAFC9A6513D80FE5A7444495B9E39D097` |
| `THOTH_NEURAL_DESIGN_v0.7.md` | `1sZMwMX8ep4iIuq43hwC3NLzStYq3mCv3` | `2026-12-07T23:28:31.146Z` | 13.054 | `4EE9F3795C44AFB0BF201071AF5A1AEC129DB33618A552E636A8BA75BF680500` |
| `THOTH_TECHNICAL_SPEC_v0.8.md` | `1wI-DmL40vhlc_T5_P4nVQodoP82dfgDI` | `2026-12-07T23:28:33.436Z` | 11.884 | `8883CC2CCFFF8C899764DF02E05FFA6B8A0A3BB31317E5545518D9CD7B3AF237` |

---

## 2. Inventário Local Integral de `_WORKCOPY_MISSAO_01_REV7.1/` (11 Arquivos) `(FATO DA PASTA)`

| # | Arquivo em `_WORKCOPY_MISSAO_01_REV7.1/` | Bytes | Linhas | Prefixo SHA-256 (16) | SHA-256 Integral | Estado |
|---:|---|---:|---:|---|---|---|
| 1 | `CHANGELOG_MISSAO_01_REV7.1.md` | 14.216 | 78 | `40E347D56EF9A6D5` | `40E347D56EF9A6D51C1462F60A454CB5310F4FA838FFBEFCE24969DEC04C3FC3` | Novo (REV7.1) |
| 2 | `GEMINI_REVIEW_THOTH_v0.7.md` | 10.133 | 66 | `5220E8FC4B049668` | `5220E8FC4B04966897AF3AF89B720BE6863C2FF7C591CEF24F812F30C58629E1` | Atualizado (`N5`, `N6`) |
| 3 | `REV7.1_INDEPENDENT_VALIDATION.md` | 14.678 | 116 | `77902D7B32CDFCB7` | `77902D7B32CDFCB7D8F6FE7C74850BF0C493E08D826C56F48A2B0A2796378418` | Novo (`N6`) |
| 4 | `THOTH_COGNITIVE_DESIGN_v0.7.md` | 39.536 | 225 | `1158A7D8E97AF742` | `1158A7D8E97AF7426A0366477510BE3B975DFFC05E53B4344A9987A6814BDDD2` | Atualizado (`N1`–`N4`) |
| 5 | `THOTH_DECISION_REGISTER_v0.7.md` | 10.951 | 66 | `5945ADCBAE49269C` | `5945ADCBAE49269C272F2DEBB23006B4C02AFAAF937C74271D9F4D4EC5799F2F` | Atualizado (`N1`–`N6`) |
| 6 | `THOTH_EXPERIMENT_PLAN_v0.7.md` | 20.247 | 74 | `F7DBF7D3FE529849` | `F7DBF7D3FE52984939ECDA9410BCB5D75794B8B4C386F404D3ABB561EC143239` | Atualizado (`N1`–`N4`, `N6`) |
| 7 | `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | 11.873 | 104 | `BBF7F774CF6581E4` | `BBF7F774CF6581E4B4E5E7CFCF09EB670A105648CF5E4CA3AB4A30C853CA8E84` | Atualizado (`N1`–`N6`, S5) |
| 8 | `THOTH_INTERFACE_CONTRACTS_v0.7.md` | 30.639 | 436 | `9F7E7C7422A83F14` | `9F7E7C7422A83F146A53E103F64FE2CBCE7B774F59BEC01FE267D9D042FD40DA` | Atualizado (`N1`–`N4`; `0.7.0-draft`) |
| 9 | `THOTH_NEURAL_DESIGN_v0.7.md` | 13.054 | 116 | `4EE9F3795C44AFB0` | `4EE9F3795C44AFB0BF201071AF5A1AEC129DB33618A552E636A8BA75BF680500` | **Idêntico byte-a-byte à REV7** |
| 10 | `THOTH_TECHNICAL_SPEC_v0.8.md` | 11.846 | 111 | `30DC640F0CE64186` | `30DC640F0CE64186A6BA87A05E04247C249CC3D9DE47CEB88E6335554D7274C3` | Atualizado (`N1`–`N4`, §4) |
| 11 | `REV7.1_INTEGRITY_MANIFEST.md` | *(este arquivo)* | *(este arquivo)* | *(reportado externamente)* | *(não auto-embutível por propriedade do SHA-256; reportado no relatório final de entrega)* | Novo (`N5`, integridade) |

---

## 3. Relatório de Diferenças (`REV7` → `REV7.1`)

| Documento REV7 | Documento REV7.1 | Bytes (`REV7 → REV7.1`) | Delta Bytes | Linhas (`REV7 → REV7.1`) | Delta Linhas | Resumo Objetivo das Alterações |
|---|---|---|---:|---|---:|---|
| `THOTH_TECHNICAL_SPEC_v0.8.md` | `THOTH_TECHNICAL_SPEC_v0.8.md` | `11.884 → 11.846` | `-38` | `111 → 111` | `0` | INV-02/03/04/05 atualizados para `N1`–`N4`; Mermaid atualizado; lista §4 de documentos irmãos atualizada para REV7.1 (11 arquivos). |
| `THOTH_NEURAL_DESIGN_v0.7.md` | `THOTH_NEURAL_DESIGN_v0.7.md` | `13.054 → 13.054` | **`0`** | `116 → 116` | **`0`** | **Inalterado byte-a-byte** (SHA-256 idêntico `4EE9F3795C44AFB0...` — não afetado por `REV7.1-N1`–`N6`). |
| `THOTH_COGNITIVE_DESIGN_v0.7.md` | `THOTH_COGNITIVE_DESIGN_v0.7.md` | `41.246 → 39.536` | `-1.710` | `244 → 225` | `-19` | Adicionadas §4.2.1 (9 estados fechados nos 4 domínios + `EXCLUSIVE_DOMAIN_EXHAUSTED`), §4.2.2 (decomposição celular 1D sem `epsilon`, *lazy min-heaps* `H_L`/`H_R` em `O(n log n)`, cobertura gulosa mínima em `O(m log m)`), `active_undercutter_ids`/`undercutter_records` (§2.2/§4.3) e alinhamento `P-MEM-01` (§3.2/§4.1); tabela §1 substituída pelo resumo cirúrgico REV7.1. |
| `THOTH_INTERFACE_CONTRACTS_v0.7.md` | `THOTH_INTERFACE_CONTRACTS_v0.7.md` | `28.053 → 30.639` | `+2.586` | `328 → 436` | `+108` | Mantido `0.7.0-draft`; adicionada **§3.1** (matriz individual `APPEND_CLAIM`/`APPEND_EVIDENCE`/`APPEND_UNDERCUT` + `INVALID_INITIAL_INTRINSIC_STATUS`), adicionados `active_undercutter_ids`/`undercutter_records` em §4.1/§4.1b, criado exemplo JSON **§4.1c** (`BOOLEAN` + `UNDERCUTS` parcial), atualizada §5. |
| `THOTH_EXPERIMENT_PLAN_v0.7.md` | `THOTH_EXPERIMENT_PLAN_v0.7.md` | `21.447 → 20.247` | `-1.200` | `77 → 74` | `-3` | Atualizados `EXP-C1b`, `EXP-C1c`, `EXP-C4a`, `EXP-C4b`, `EXP-C9` e `EXP-I1` (**23 cenários**, incluindo (22)–(23) para `REV7.1-N3`); referenciado manifesto `REV7.1_INDEPENDENT_VALIDATION.md`; tabela §1 substituída pelo resumo REV7.1. |
| `THOTH_DECISION_REGISTER_v0.7.md` | `THOTH_DECISION_REGISTER_v0.7.md` | `11.137 → 10.951` | `-186` | `66 → 66` | `0` | Escopo atualizado para REV7.1 (`N1`–`N6`); todas as 16 propostas `D-007`–`D-022` preservadas estritamente `PENDENTES`; `D-019` exclusiva do responsável; gate `M3` = `D-008 + D-019 + D-020`. |
| `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | `THOTH_IMPLEMENTATION_ROADMAP_v0.7.md` | `12.563 → 11.873` | `-690` | `105 → 104` | `-1` | Marcos `M0`, `M1`, `M2-B` e `M5` (23 cenários `EXP-I1`) atualizados para REV7.1 e Snapshot S5; mantida proibição de sincronização sem autorização. |
| `GEMINI_REVIEW_THOTH_v0.7.md` | `GEMINI_REVIEW_THOTH_v0.7.md` | `9.699 → 10.133` | `+434` | `67 → 66` | `-1` | Adicionados resumo `REV7.1-N1`–`N6`, **Snapshot S5** (`2026-12-07T23:43:15Z`, preservando S0/S4) e ponte para `REV7.1_INDEPENDENT_VALIDATION.md`. |
| `CHANGELOG_MISSAO_01_REV7.md` | `CHANGELOG_MISSAO_01_REV7.1.md` | `9.611 → 14.216` | `+4.605` | `63 → 78` | `+15` | Novo changelog cirúrgico com matriz 1-para-1 `REV7.1-N1`–`N6` e matriz de preservação e governança. |
| *(inexistente na REV7)* | `REV7.1_INDEPENDENT_VALIDATION.md` | `0 → 14.678` | `+14.678` | `0 → 116` | `+116` | Novo manifesto documental de reprodutibilidade das 5 suítes matemáticas auxiliares (`T1`–`T5`, seeds `20261207` e `202612071`). |
| *(inexistente na REV7)* | `REV7.1_INTEGRITY_MANIFEST.md` | *(novo)* | *(novo)* | *(novo)* | *(novo)* | Novo manifesto de integridade, Snapshot S5, inventário SHA-256, diff `REV7 → REV7.1` e preservação/governança. |

---

## 4. Matriz de Preservação de Artefatos Oficiais e Históricos `(FATO DA PASTA)`

| Artefato / Diretório | Localização | Quantidade | Estado de Preservação | Evidência Criptográfica / Estrutural |
|---|---|---:|---|---|
| **Documentos Fundadores (`00_FOUNDATION/`)** | Local + Drive | 3 `.docx` | **100% IMUTÁVEIS** | Carta de Fundação: `EFB8D1087F7A3B43BD2C0F549896D7B9863F1FEF99CD96D68B6A8458F90012C9`; Spec v0.1: `AAA9B6AEE80AD690169BA772B6C18C9407D338AAB34C51FC6D334BE0350BA109`; Prompt Mestre: `C66C6E8871F75EF0BD87046253CAC9164C3FA85230DC461AE7899FFBA9B2794B`. |
| **Auditoria Independente REV6 (`01_RESEARCH/`)** | Local + Drive | 1 `.md` local (+ 5 Google Docs no Drive) | **100% IMUTÁVEIS** | `THOTH_INDEPENDENT_AUDIT_REV6.md`: `9171659BE2FE9CA84B60878FE545EF72608644481015F9138BA7139720539386`; 6 itens preservados no Drive S5. |
| **Pastas Oficiais `02_NEURAL_MODEL/` a `12_BACKUPS/`** | Local + Drive | 11 pastas | **100% VAZIAS / IMUTÁVEIS** | Zero arquivos, zero código, zero schemas, zero bancos SQLite, zero datasets, zero checkpoints. |
| **Cópias Históricas Locais (`REV1`–`REV5` e `REV7`)** | Local (`_WORKCOPY_MISSAO_01/` .. `_REV5/`, `_REV7/`) | 53 `.md` (8+9+9+9+9+9) | **100% IMUTÁVEIS** | Todos os 53 hashes SHA-256 conferidos byte-a-byte sem qualquer alteração. |
| **Cópia Histórica REV6 (`_WORKCOPY_MISSAO_01_REV6/`)** | Google Drive (`1cgm55XlIAcSs6KTcdMNPWvNws1CYNzy8`) | 9 `.md` | **100% IMUTÁVEL** | Nenhuma operação de escrita executada no Google Drive durante a Missão REV7.1. |
| **Higiene Global do Workspace `Thoth.ai/`** | Disco local | Apenas `.docx` e `.md` | **100% CONFORME** | Zero arquivos `.py`, `.json`, `.yaml`, `.sql`, `.db`, `.sh`, `.ps1` ou binários em todo o diretório `Thoth.ai/`. |

---

## 5. Matriz de Governança e Conformidade da Missão REV7.1

| Regra Obrigatória da Missão REV7.1 | Status | Confirmação |
|---|---|---|
| Preparação exclusivamente local em `_WORKCOPY_MISSAO_01_REV7.1/` | **CONFORME** | Diretório criado apenas localmente; nenhum arquivo fora dele modificado. |
| **Proibição de modificação/sincronização do Google Drive oficial (§10)** | **CONFORME** | Zero comandos de escrita/upload no Drive; sincronização aguarda autorização expressa. |
| Versão contratual mantida em `0.7.0-draft` (sem congelamento) | **CONFORME** | Nenhum JSON Schema executável criado; congelamento mantido para `M1`. |
| Decisões fundadoras `D-001`–`D-006` preservadas | **CONFORME** | Mantidas intactas em `THOTH_DECISION_REGISTER_v0.7.md`. |
| Todas as 16 decisões `D-007`–`D-022` mantidas estritamente `PENDENTES` | **CONFORME** | Nenhuma decisão promovida automaticamente; `D-019` exclusiva do responsável. |
| Gate uniforme de dados `M3` = `D-008 + D-019 + D-020` | **CONFORME** | Verificado em 100% dos documentos da REV7.1. |
| Nenhum dataset baixado, nenhum treinamento iniciado, nenhum código executado | **CONFORME** | Escopo 100% documental; validação matemática auxiliar documentada em `REV7.1_INDEPENDENT_VALIDATION.md`. |
