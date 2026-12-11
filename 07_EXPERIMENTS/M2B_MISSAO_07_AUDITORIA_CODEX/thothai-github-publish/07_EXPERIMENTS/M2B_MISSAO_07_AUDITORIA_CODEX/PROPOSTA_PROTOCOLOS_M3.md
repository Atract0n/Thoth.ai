# THOTH.ai — Proposta de revisão dos protocolos de M3

**Escopo:** preparação documental e testes sintéticos em CPU. A proposta complementa o planejamento v0.1 da Missão 06 e preserva os documentos cobertos pelo seu manifesto.

## F1 e F2 — Divisão, lacre e tokenizador

1. F1 registra os identificadores dos documentos por split, os hashes dos bytes normalizados e o hash do manifesto. O resultado de F1 para teste é um artefato bruto selado e identificado como tal.
2. F2 ajusta o tokenizador usando exclusivamente os documentos de treino e grava o SHA-256 do tokenizador congelado antes de ler validação. Depois disso o processo pode aplicar o tokenizador de forma somente leitura sobre a validação e gerar os shards e métricas previstos. O teste permanece lacrado até M4. Qualquer requisito de test.bin específico de um tokenizador passa para a preparação controlada de M4.
3. Cada artefato derivado registra o hash do manifesto de entrada, o hash do tokenizador, a versão do normalizador e a ordem dos documentos. Mudança em qualquer insumo invalida a comparação anterior.

## EXP-N3 — Comparação em bits por byte

Usar o mesmo texto normalizado de validação para ambas as variantes e para o unigrama. Calcular BPB agregado como a soma das perdas em nats dividida por ln(2) e pelo total de bytes UTF-8 correspondentes. Fixar antes do ensaio a convenção sobre tokens especiais e posições mascaradas. Os bytes contados devem corresponder às posições avaliadas. Agregar perdas e bytes antes da divisão, inclusive em relatórios por domínio.

Publicar BPB absoluto e diferença pareada contra o unigrama. Proposta para o critério mínimo de superioridade: diferença positiva com limite inferior acima de zero em intervalo bootstrap pareado por documento de 95%, com semente e número de reamostragens registrados antes do piloto. O limiar de ganho material, se exigido, deve constar da especificação do ensaio.

## EXP-N4 — Retomada verificável em 100 passos

Fixar a sequência de batches, incluindo o tratamento do último batch de cada época, antes de comparar o controle contínuo e o ramo retomado. Com 1.000.000 tokens e janela efetiva de 16.384, uma política que preserva a cauda produz 62 batches por época. O batch 61 contém 576 tokens válidos e o batch 62 inicia a próxima época. Preencher a cauda quando necessário à forma esperada pelo modelo e aplicar a máscara de perda apenas às posições válidas. A aplicação dessa regra ao carregador real ainda requer teste de integração.

Gravar após os passos 0–49 e retomar no passo 50. Persistir modelo, otimizador, scheduler, scaler, estado de RNG, manifesto de dados, cursor e próxima posição. Comparar exatamente os hashes, a sequência de batches, a época, o cursor e os contadores. Para perdas e tensores na T4, calibrar as tolerâncias absolutas e relativas com repetições contínuas sob a mesma configuração e fixá-las antes do ensaio de retomada. O protocolo em CPU verifica as identidades de batches, o ponto de retomada e a cauda sintética.

## Verificação desta proposta

- [Quatro testes sintéticos](m3-protocol-validation.log) exercitam a fronteira treino/validação/teste, a equivalência das 100 identidades de batch, a normalização de BPB e o controle negativo de adulteração.
- [Regressões do DEV9](m3-dev9-regressions.log) exercitam a retomada atômica local e os controles focais da correção B03-R.
- A execução do caminho T4/Drive e o ensaio de dados reais pertencem ao Gate Zero e aos estágios autorizados depois dele.

## Integração verificada contra o DEV9

O [teste de integração](validate_m3_dev9_integration.py) executou o código do ZIP DEV9 em CPU. O ByteTokenizer preservou cinco amostras após NFC e decodificação UTF-8 estrita, incluindo acentos combinantes e emoji. O checkpoint nativo recuperou todos os tensores de modelo byte a byte e o cursor em metadados JSON opcionais. O manifesto nativo cobre o arquivo de pesos e os metadados. Os estados de otimizador, scheduler, scaler e RNG estão fora da persistência nativa observada. [Saída da execução](m3-dev9-integration.log)

### Contrato recomendado para o checkpoint de treino M3

- Preservar o caminho de leitura DEV9 e versionar o formato de M3 no workspace isolado. Um consumidor de M3 deve exigir o estado completo para retomar EXP-N4.
- Incluir no manifesto da geração todos os arquivos de estado, com tamanho e SHA-256. Usar safetensors para tensores e JSON com esquema versionado para escalares, grupos do otimizador, scheduler, scaler, estado de RNG, identidade dos insumos e cursor. Vincular estados de parâmetros a nomes estáveis.
- Ao carregar, conferir manifesto, hashes, cobertura do estado, nomes, shapes e tipos antes de publicar o estado restaurado. Só avançar o ponteiro da geração após validar todos os arquivos. Na cópia para Drive, comparar o conteúdo copiado antes de tornar a geração elegível para retomada, conforme a autorização aplicável.
- Testes de aceite em M3: trajetória contínua versus retomada após passo 49, retomada na fronteira de época, remoção individual de cada estado obrigatório, alteração de um byte em cada arquivo, incompatibilidade de manifesto de dados ou tokenizador, falha durante cópia e recuperação da última geração íntegra. Realizar o teste local determinístico primeiro e o teste T4/Drive com as tolerâncias aprovadas antes do piloto.

O controle local comprova a persistência do modelo e do cursor e estabelece a lacuna para EXP-N4. A primeira execução do verificador usou um literal incorreto para o nome do arquivo de metadados. O verificador final usa as constantes do módulo DEV9 e passou integralmente.

### Prova experimental em CPU da retomada de 100 passos

O [experimento independente](validate_m3_resume_cpu.py) usa um modelo mínimo com dropout, AdamW, StepLR, GradScaler CPU e batches sintéticos. A trajetória contínua e a retomada após o passo 49 coincidiram exatamente nos 100 passos, inclusive nas perdas, cursores, taxa de aprendizado, escala, pesos finais, estados do otimizador e RNG CPU. Os dois controles negativos rejeitaram adulteração dos arquivos JSON e safetensors. O experimento carrega safetensors a partir dos bytes para permitir a mutação controlada dos arquivos no Windows, onde a primeira tentativa encontrou o arquivo mapeado em memória.

A prova usa um formato mínimo próprio do ensaio. O uso de memória dessa leitura integral e a ausência de uma publicação atômica de gerações limitam sua aplicação ao modelo pequeno do teste. O carregador real, o modelo M3, a persistência em Drive e o caminho CUDA ainda exigem validação de integração. [Log](m3-resume-cpu.log)

### Publicação atômica da geração experimental

O [ensaio de publicação](validate_m3_atomic_cpu.py) testou a gravação local dos arquivos, o vínculo do ponteiro ao SHA-256 do manifesto e a troca do ponteiro por os.replace. A interrupção simulada após gravar a nova geração e antes da troca preservou o ponteiro do passo 50. A restauração reproduziu a sequência até o passo 62, incluindo a transição de época. Uma publicação subsequente recuperou o passo 63. A alteração do manifesto foi rejeitada antes de carregar tensores. [Log de validação](m3-atomic-cpu.log)

A prova cobre uma falha injetada no processo em filesystem local. Para a integração em M3, recomenda-se validar separadamente durabilidade após desligamento, comportamento na sincronização do Drive, limpeza segura de gerações órfãs e concorrência entre publicadores. A troca local do ponteiro, por si só, não demonstra a ordem de visibilidade de arquivos em um destino sincronizado.

### Referência exata para GATE-LEAK-01

O [oráculo sintético](validate_m3_leak_oracle.py) compara todos os pares entre splits após decodificação UTF-8 estrita, normalização NFC e colapso de espaços. Aplica SHA-256 contra duplicação exata e Jaccard sobre 5-gramas de palavras para duplicação aproximada. Os quatro testes cobrem NFC, espaços e controles, inclusão de Jaccard exatamente igual a 0,80, exclusão abaixo do limiar, pares de documentos curtos sem shingles, comparação val/test e rejeição de entrada inválida ou identidade duplicada. [Log](m3-leak-oracle.log)

**Recomendação de aceitação.** Usar MinHash LSH para propor pares na triagem e Jaccard exato para confirmar candidatos. A ausência de candidatos na LSH, por si só, é insuficiente para declarar 0% de vazamento. No piloto, medir o custo da auditoria exata sobre os pares entre splits, usar a referência exata em todos os pares viáveis ou empregar um índice com garantia demonstrada de completude no limiar. Executar a auditoria antes do lacre, emitir apenas identificadores, contagens e hashes no relatório e manter o conteúdo de test fora da rotina de ajuste do tokenizador. O teste de sobreposição residual de 13-gramas permanece um diagnóstico próprio.

### Índice invertido completo de 5-gramas

O [ensaio de indexação](validate_m3_leak_index.py) compara um índice invertido com a referência que percorre todos os pares entre splits. Qualquer par com Jaccard de pelo menos 0,80 compartilha um 5-grama e aparece nas listas do índice, desde que os conjuntos de 5-gramas sejam não vazios. Um índice SHA-256 cobre duplicatas exatas sem 5-gramas. O algoritmo verifica o limiar por aritmética inteira.

A saída coincidiu em 80 corpora sintéticos com duplicatas injetadas, no cenário denso de 4.800 pares e no cenário de 800 documentos. O desenho inicial do cenário denso produzia Jaccard de 0,75. Corrigi a amostra para exercitar exatamente 0,80. Os [tempos registrados](m3-leak-index.log) correspondem a uma passagem local em dados sintéticos. Postagens densas por boilerplate ainda podem gerar custo quadrático. Recomenda-se medir densidade e memória no piloto e validar o índice de produção contra a referência.

### Shards uint16 e cursor em mmap

O [teste sintético](validate_m3_mmap.py) escreve tokens little-endian uint16 e offsets uint64. Verifica os hashes por streaming antes de mapear o shard em modo somente leitura. O checkpoint liga o cursor ao hash externo do manifesto. Os três testes cobrem janelas restritas a um documento, EOS como último target, padding excluído pela máscara, retomada na fronteira entre documentos e rejeição de adulteração do shard, dos offsets ou do manifesto. [Log](m3-mmap.log)

A janela deste protótipo pertence ao protocolo que respeita fronteiras documentais. O baseline de empacotamento contínuo com EOS e a ablação de máscara de atenção por documento precisam ser comparados separadamente. A máscara de perda do padding protege os rótulos e não valida o backend de atenção. Recomenda-se carregar e verificar os artefatos uma vez por sessão, incluir versão da política de janelas e parâmetros no cursor de produção e medir DataLoader, H2D, backend SDPA e guardrail RAM nos ensaios M3-F3 autorizados.

### Tokenizador BPE de referência

O [ensaio BPE](validate_m3_bpe_reference.py) mantém os 256 bytes base, preserva espaços e pontuação, separa dígitos em grupos curtos e resolve frequências empatadas pela ordem lexicográfica dos IDs. Os [quatro testes](m3-bpe-reference.log) passaram para a leitura exclusiva de treino no ajuste, vínculo do artefato ao SHA-256 de treino, repetibilidade, reversibilidade estrita em amostras novas, ausência de UNK e fronteiras de pré-tokenização.

A implementação de referência usa poucas fusões sintéticas e reconta pares a cada iteração. Ela não valida escala, compressão em corpus PT-BR ou desempenho de produção. Recomenda-se fixar a versão da pré-tokenização e a regra de desempate no manifesto de produção e comparar a implementação otimizada com esta referência em fixtures comuns. O plano de auditoria deve distinguir o processo de fit da avaliação pós-congelamento e verificar os acessos a splits em ambas as fases.

### Ensaio integrado de tokenização, shards e BPB

O [ensaio offline](validate_m3_offline_pipeline.py) reutiliza a referência BPE, o ByteTokenizer DEV9, os shards sintéticos mapeados em memória e a agregação BPB. O ajuste do BPE leu somente treino. Após congelar o manifesto, as duas variantes codificaram os mesmos documentos de validação e recuperaram todos os tokens de conteúdo dos shards. BOS, EOS e padding ficaram fora do cálculo da perda. O unigrama com suavização aditiva foi estimado sobre treino e pontuado sobre os mesmos 48 bytes de validação em ambos os casos.

O caminho byte produziu 48 tokens e 6,13197 BPB. O BPE de referência produziu 31 tokens e 4,59605 BPB. Dois processos produziram métricas e hashes idênticos. [Saída do ensaio](m3-offline-pipeline.log)

Os resultados usam quatro frases sintéticas de treino e duas de validação, com unigrama apenas. O ensaio valida o encadeamento da métrica e a recuperação dos targets. Os resultados não sustentam seleção de variante ou estimativa de desempenho linguístico. Recomenda-se preservar o ensaio como teste de integração e registrar as métricas de corpus aprovado por documento e domínio no plano de M3.
