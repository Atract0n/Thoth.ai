# THOTH_M3_DATA_GOVERNANCE_v0.1 — Governança Jurídica de Corpora, Licenças, LGPD e Gate `D-008 + D-019 + D-020`

**Projeto:** THOTH.ai — Privado e Proprietário (`D-019`)  
**Marco:** `M3` (Preparação Documental — Missão 06)  
**Aviso obrigatório:** *Este documento estabelece controles técnicos e procedimentais internos de governança de dados; **não** constitui parecer nem aconselhamento jurídico formal.*  
**Regra inviolável (`M1-R4` / `D-008`):** **ZERO bytes de corpus real podem ser baixados, copiados ou ingeridos antes da aprovação expressa conjunta de `D-008 + D-019 + D-020` e do manifesto de fontes por item.**

---

## 1. Gate Conjunto Obrigatório: `D-008 + D-019 + D-020`

Nenhuma etapa de coleta ou pré-processamento em `05_DATASETS/` pode iniciar sem o cumprimento simultâneo dos três pilares:

1. **`D-019` (Licenciamento Próprio do THOTH.ai — Escolha Exclusiva do Responsável):**
   - Estado vigente: **Privado e Proprietário** (nenhuma licença pública concedida).
   - Implicação direta para corpora: fontes sob licenças *copyleft* / *ShareAlike* (`CC BY-SA`, `GFDL`) ou com restrição não-comercial (`CC BY-NC`, `CC BY-NC-SA`) **não** podem entrar no corpus v0.1 privado/proprietário sem parecer jurídico explícito, permanecendo bloqueadas ou em quarentena.
2. **`D-008` (Auditoria de Direitos Autorais e Licenças por Item/Documento):**
   - Proibida a aprovação "em bloco" de crawls web heterogêneos.
   - Cada documento ingerido deve possuir registro estruturado obrigatório no manifesto (`item_id`, `source_collection`, `canonical_url_or_doi`, `acquired_at_utc`, `declared_license_spdx`, `license_evidence_field`, `raw_sha256`, `cleaned_sha256`, `pii_audit_status`).
   - Qualquer item sem licença explícita verificável ou com licença incompatível com `D-019` é rejeitado automaticamente em modo *fail-closed*.
3. **`D-020` (Conformidade LGPD — Lei nº 13.709/2018 e Segurança de Dados):**
   - **Princípio da minimização e exclusão de PII:** textos que contenham dados pessoais identificáveis (nomes de pessoas físicas em processos judiciais individuais, CPF, RG, telefones, e-mails, endereços residenciais, dados sensíveis Art. 5º II da LGPD) são **excluídos** do corpus piloto.
   - **Regex PII é apenas camada auxiliar:** expressões regulares detectam padrões formatados (CPF, CNPJ, e-mail, telefone, CEP), mas **não garantem** ausência de dados pessoais não estruturados; portanto, a seleção primária de fontes deve priorizar **documentos impessoais de caráter normativo, técnico-científico ou literário em domínio público**.
   - **Preservação de `P-EPI-01` e `write_autonomy_enabled = False`:** zero conversas reais de usuários entram em `05_DATASETS/` ou em `EPISODIC`.

---

## 2. Matriz de Auditoria Jurídica dos Candidatos a Corpus PT-BR (Piloto `1M`–`5M` Tokens)

Para um piloto controlado de `1M`–`5M` tokens (`~4 MB` a `~25 MB` de texto UTF-8 limpo em PT-BR), **não** há necessidade de crawls massivos da web. Um corpus enxuto, limpo, variado e 100% auditável por item reduz risco jurídico, elimina lixo web e maximiza a qualidade do sinal linguístico.

| Fonte Candidata PT-BR | Enquadramento Legal / Licença Verificada | Risco de PII (LGPD) | Elegibilidade Proposta para Piloto M3 v0.1 | Condição Obrigatória Antes de Download |
|---|---|---|---|---|
| **1. Legislação Federal Brasileira (normas gerais: CF/88, Códigos Civil/Penal/CPC/CDC/CLT/CTN, Leis Federais gerais)** | Lei nº 9.610/1998, Art. 8º, IV (textos de tratados, leis, decretos, regulamentos não são objeto de proteção autoral). | **Muito baixo** (se restrito estritamente a normas abstratas/gerais, excluindo decretos de nomeação individual, pensões ou processos). | **CANDIDATO PRIMÁRIO (Tier A)** — alvo `25%–35%` do piloto | Filtro explícito excluindo atos individuais/nomeações + varredura PII + manifesto por diploma legal. |
| **2. Artigos Científicos SciELO Brasil (somente itens verificados `CC BY 4.0`)** | Licença declarada por artigo nos metadados XML/OAI-PMH (`CC BY 4.0` permite uso privado/comercial com atribuição; **excluir** `CC BY-NC`, `CC BY-ND`, `CC BY-SA`). | **Baixo** (remover cabeçalhos de e-mail de correspondência de autores e agradecimentos com dados pessoais; manter corpo técnico-científico + atribuição no manifesto). | **CANDIDATO PRIMÁRIO (Tier A)** — alvo `35%–45%` do piloto | Verificação programática por artigo (`license == CC-BY-4.0`) + registro de DOI e atribuição no manifesto. |
| **3. Literatura e Ensaios em Português em Domínio Público (ex.: Machado de Assis, Aluísio Azevedo, Euclides da Cunha, Lima Barreto — autores falecidos há > 70 anos, Art. 41 Lei 9.610/98)** | Domínio público brasileiro comprovado por data de falecimento do autor + verificação de ausência de direitos conexos de edição moderna (notas de rodapé/prefácios modernos devem ser removidos). | **Inexistente** (obras históricas/ficção). | **CANDIDATO PRIMÁRIO (Tier A)** — alvo `20%–30%` do piloto | Verificação de data de óbito (`< 1955`), remoção de aparato editorial moderno e checagem de ortografia/normalização NFC. |
| **4. Documentação Técnica e Manuais de Software Livre em PT-BR (`MIT`, `BSD`, `Apache-2.0`, `CC0`)** | Licenças permissivas compatíveis com projeto privado/proprietário mantendo arquivo de atribuição/notices. | **Muito baixo** (excluir logs/issues com e-mails de contribuidores). | **CANDIDATO SECUNDÁRIO (Tier B)** — opcional `0%–10%` | Verificação de arquivo `LICENSE` por repositório/commit + registro em `THIRD_PARTY_CORPUS_NOTICES.md`. |
| **5. Wikipédia PT (`ptwiki`)** | `CC BY-SA 4.0` + `GFDL`. Risco jurídico não resolvido quanto à propagação *ShareAlike* sobre pesos treinados em projeto privado (`D-019`). | Baixo a moderado (biografias de pessoas vivas). | **EM QUARENTENA JURÍDICA — EXCLUÍDA DO PILOTO v0.1** | Exige revisão jurídica dedicada + decisão expressa do responsável. |
| **6. Corpus Carolina (USP)** | Cabeçalho `CC BY-NC-SA 4.0` e licenças heterogêneas por documento. | Variável por subcorpus. | **BLOQUEADO / EXCLUÍDO DO PILOTO v0.1** | Incompatível com projeto proprietário (`NC` + `SA`) sem segregação jurídica prévia. |
| **7. FineWeb-2 (`por_Latn`) e brWaC (UFRGS)** | `ODC-By 1.0` cobre apenas a base de dados (não direitos autorais individuais dos textos); web crawls com alta incidência de PII e obras protegidas. | **Alto** (PII web não auditável por item). | **DESCARTADOS PARA v0.1** | Proibidos no piloto M3. |

---

## 3. Pipeline de Higienização, Deduplicação e Auditoria Anti-Contaminação

Antes de gerar qualquer arquivo de treino, todo corpus aprovado no gate `D-008 + D-019 + D-020` deverá passar por 6 estágios determinísticos em CPU local (com sementes fixas e hashes SHA-256 em cada fronteira):

1. **Normalização UTF-8 estrita:** decodificação estrita UTF-8 (rejeitando sequências inválidas), normalização Unicode `NFC` (coerente com `thoth-norm-v1`), preservação integral de acentuação PT-BR (`á, à, â, ã, é, ê, í, ó, ô, õ, ú, ç`), remoção de caracteres de controle não imprimíveis.
2. **Filtro estrutural e de qualidade:** descarte de documentos abaixo de `200` bytes úteis, proporção anômala de dígitos/símbolos (`> 40%`), linhas repetitivas de navegação/cabeçalho e blocos não-PT-BR (verificação de perfil linguístico básico em PT-BR).
3. **Camada técnica auxiliar de varredura PII (LGPD):** detecção e quarentena/descarte (não mascaramento silencioso quando o documento for pessoal) de padrões de CPF (`\d{3}\.\d{3}\.\d{3}-\d{2}`), e-mails, telefones brasileiros, RG e chaves Pix; amostragem manual auditada de `>= 50` documentos aleatórios antes do congelamento do manifesto.
4. **Deduplicação exata e quase-exata em nível de documento:**
   - Exata: hash SHA-256 sobre texto normalizado (`whitespace-collapsed`).
   - Quase-exata: *shingling* de 5-gramas de palavras + **MinHash LSH** (Jaccard `>= 0.80` -> descarte do duplicado preservando o registro canônico).
5. **Particionamento estratificado por documento e por fonte (`train` / `val` / `test`):**
   - Divisão **estritamente em nível de documento inteiro** (jamais fatiar o mesmo documento entre splits) e estratificada por domínio (`Legislação`, `SciELO`, `Domínio Público`):
     - `train`: **`85%`**
     - `val`: **`10%`** (usado em `EXP-N3`, ablações M3 e seleção de hiperparâmetros)
     - `test`: **`5%`** (**CONGELADO POR SHA-256** em M3; proibido inspecionar ou otimizar sobre `test` durante M3; reservado exclusivamente à avaliação única `EXP-N5` em M4).
6. **Auditoria de vazamento pré-treino (`GATE-LEAK-01`):**
   - Exigência obrigatória: **`0,0%`** de documentos duplicados ou quase-duplicados (Jaccard `>= 0.80`) entre `train` e `val`/`test`.
   - Medição e registro de sobreposição residual de `13`-gramas de caracteres/palavras entre `train` e `val`/`test`, categorizando citações legais legítimas (ex.: referências constitucionais) separadamente de duplicação indevida.

---

## 4. Política de Armazenamento e Imutabilidade dos Dados (`05_DATASETS/`)

- Todos os arquivos brutos e processados permanecem estritamente privados (`D-019`) em armazenamento privado do projeto (`05_DATASETS/m3_ptbr_pilot_v0.1/`).
- Um manifesto imutável `CORPUS_MANIFEST_SHA256.json` registra cada item aprovado, sua licença, seu split (`train`/`val`/`test`) e seu hash SHA-256.
- O arquivo `test.bin` (e `test_raw.jsonl`) recebe hash SHA-256 lacrado no início de M3 e só pode ser aberto no marco `M4` (`EXP-N5`).
