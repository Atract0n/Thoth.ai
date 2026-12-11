# THOTH.ai — Matriz de evidências e prontidão de M3

**Estado:** preparação científica e documental autorizada pela Missão 06. Evidências experimentais restritas a CPU e dados sintéticos.

| Etapa | Evidência disponível | Evidência necessária para fechar |
|---|---|---|
| G-M3-01 | Registro de encerramento e 220 testes DEV9 em CPU | Marco anterior registrado como atendido na especificação. |
| G-M3-02 | Auditoria documental, quatro achados e protocolo complementar testado | Incorporar as decisões de protocolo à revisão formal do planejamento. |
| G-M3-03 | Requisitos D-008, D-019 e D-020 identificados no plano | Ata do responsável e lista de fontes com evidência por item. |
| G-M3-04 | Orçamento e restrições registrados como proposta | Autorização expressa para implementação e eventual consumo de créditos. |
| F0 | 49 arquivos M1.2 e 60 arquivos DEV6 idênticos no ZIP DEV9, ancestralidade Git conferida e 220 regressões acumuladas reproduzidas em DEV9 | Workspace M3 isolado autorizado e repetição das verificações no workspace derivado conforme o roteiro. |
| F1 | Normalização, oráculo exato e índice de vazamento validados em amostras sintéticas | Implementação no workspace M3, auditoria PII, manifesto do corpus aprovado, splits e lacre reais. |
| F2 | BPE de referência validado, fit isolado, reversibilidade e cálculo de BPB em bytes comuns | Tokenizador de produção com vocabulário 8.192 e medições no corpus aprovado. |
| F3 | Shards uint16, offsets, máscara e cursor testados em CPU | Loader no caminho de treino, desempenho e RAM com os parâmetros definidos para T4. |
| F4 | Retomada determinística de 100 passos em CPU, rejeição de adulteração e publicação atômica local | Checkpoint integral no modelo M3 e comparação no caminho T4/Drive autorizado. |
| F5 | Referência sintética para métrica e critérios de aceitação propostos | Piloto real, métricas por domínio, estabilidade AMP e ablações autorizadas. |
| F6 | Esta matriz e logs de pré-validação | Pacote experimental de M3, manifesto e parecer sobre as execuções reais. |

Os artefatos canônicos de DEV8 e DEV9 permanecem nos baselines originais. O registro da Missão 06 reserva dois arquivos originais do parecer anterior do ChatGPT, distintos dos logs produzidos nesta auditoria. E-07 permanece uma lacuna de procedência da inclusão no Drive, com o aceite M2-B já registrado pela Missão 06.

- [Registro da Missão 06](../../11_DOCUMENTATION/THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0.md)
- [Especificação de M3 e seus portões](../../11_DOCUMENTATION/THOTH_M3_PLANNING_SPEC_v0.1-draft.md)
- [Roteiro M3-F0 a M3-F6](../../11_DOCUMENTATION/THOTH_M3_IMPLEMENTATION_ROADMAP_v0.1.md)
- [Protocolos complementares](PROPOSTA_PROTOCOLOS_M3.md)
- [Reexecução integrada](m3-offline-validation.log)

## Reprodução

Executar `python run_m3_offline_validation.py` com um interpretador que disponha de NumPy, PyTorch CPU e safetensors. A execução descrita no log usa Python 3.15.1, NumPy 2.5.5, PyTorch 2.15.0+cpu e safetensors 0.8.0. O script confere o SHA-256 do ZIP e extrai o código em diretório temporário para cada rodada. Os testes interrompem a bateria ao primeiro erro.


A [comparação de baselines](m3-protected-baselines.json) registra caminho e SHA-256 de cada membro protegido. A lista de M1.2 foi reconstruída pelos membros do ZIP, com exclusão explícita das quatro diferenças de empacotamento e versão. Para DEV6, o escopo usa os quatro diretórios documentados no relatório M2-B. Os totais 49 e 60 do roteiro se referem a arquivos. O total 220 se refere a testes executados. [Verificador](verify_m3_protected_baselines.py)

O [manifesto local de evidências](MANIFESTO_EVIDENCIAS_CODEX.json) registra tamanho e SHA-256 dos artefatos reunidos nesta auditoria. Use `python verify_audit_evidence.py` para conferir o pacote. A errata E-07 é um arquivo complementar fora deste diretório e permanece vinculada pelo parecer.

O [ensaio de restauração](m3-checkout-integrity.log) também confirmou 49 arquivos M1.2 e 60 DEV6 em clone temporário limpo do bundle DEV9. O verificador com `--checkout CAMINHO` rejeitou a alteração de um byte em um arquivo protegido e passou após a restauração. [Relatório por arquivo](m3-checkout-integrity.json)

## Implementação isolada autorizada

O responsável autorizou a criação do workspace e a implementação e validação com dados sintéticos em CPU. O workspace `_M3_WORKSPACE` foi clonado do bundle DEV9, na branch `m3/cpu-synthetic`, a partir de `d80297d5324d9a7beafe91eb56537e539d60a75c`. A implementação adiciona arquivos exclusivamente em `06_TRAINING/m3/`. Os 49 arquivos protegidos M1.2 e 60 DEV6 passaram na verificação no checkout após os testes. G-M3-03 e o escopo de GPU de G-M3-04 continuam sujeitos às decisões próprias do plano.

| Entregável | Evidência |
|---|---|
| Tokenizador byte-level BPE | Ajuste determinístico, congelamento vinculado ao hash de treino e paridade com referência em 40 ajustes e 400 textos sintéticos. |
| Shards e loader CPU | Publicação local, hashes verificados, mmap somente leitura, modos packed e document, cursor ligado ao manifesto e integração com uma atualização do ThothGPTModern. |
| Checkpoint local CPU | Pesos, AdamW, scheduler, GradScaler, RNG CPU e cursor em JSON/safetensors. Retomada idêntica nos 50 passos após o checkpoint do passo 50, publicação protegida contra falha local injetada e rejeição de artefatos alterados. |
| Regressões do checkout | 220 aprovadas da suíte herdada e 20 aprovadas da suíte nova, zero falhas e zero skips. |

O teste BPE de desempate inicialmente continha pares adicionais que empatavam antes do par esperado. A versão final usa um conjunto isolado para testar esse empate e conserva uma amostra mais ampla para round-trip e vínculo ao manifesto.

[Regressões DEV9](m3-workspace-dev9-regressions.log) · [Testes novos](m3-cpu-tests.log) · [Hashes da implementação](m3-cpu-source-manifest.json) · [Arquivos protegidos](m3-workspace-protected-baselines.json)

O [ensaio integrado de retomada](m3-thoth-resume-cpu.log) confirmou paridade exata no A-Nano-Byte completo em CPU, com shards sintéticos e checkpoint após o passo 50. Pesos, otimizador, scheduler, scaler, RNG CPU, perdas e cursores coincidiram até o passo 100. O traço SHA-256 é `bf775692745c20b8d09c7b38ccce31cd4c421d6d6dfbedcc89bb08a55ce64bfb`. Foi preparado um notebook de preflight T4. Sua sintaxe foi validada localmente. A execução CUDA ainda depende de uma sessão Colab disponível.

O benchmark local de I/O leu um shard sintético de 5 milhões de tokens, em lotes de 32 janelas de 512 posições. Após cinco lotes de aquecimento, 100 lotes por política apresentaram medianas de 0,432 ms em packed e 0,438 ms em document. Os p95 foram 0,782 e 0,895 ms, respectivamente. Ambos retomaram o próximo lote com paridade integral. A medição inclui leitura e empilhamento de arrays em CPU, com abertura e validação reportadas separadamente. Ela não estima transferência para GPU nem latência de treinamento Colab. [Amostras](m3-shard-cpu-benchmark.json)

O carregador agora expõe montagem de lotes pelo cursor. O teste adicional verificou retomada no lote parcial, política de descarte da cauda e rejeição de tamanho inválido. A suíte M3 em CPU tem 21 aprovações. As [amostras do benchmark atualizado](m3-shard-batched-benchmark.json) medem o caminho usado pelo carregador, em ambiente local com dados sintéticos.

A suíte autorizada em CPU passou a 30 testes. Nove casos novos validam a estrutura do manifesto por item, a ordenação determinística, arquivos sem registro, duplicatas, hashes incorretos e campos de aprovação ou PII pendentes. Os ensaios usam exclusivamente documentos sintéticos. [Suíte atualizada](m3-cpu-tests.log)

O validador do manifesto agora integra o índice invertido exato de 5-gramas. Ele exige UTF-8 NFC, detecta duplicatas após normalização de espaços e rejeita Jaccard >= 0,80 entre qualquer par de splits. Três casos de integração exercitam o limiar, o valor abaixo do limiar e a duplicação com diferenças de whitespace. Total atualizado: 33 testes M3 aprovados em CPU.

A preparação integrada foi executada com documentos sintéticos e aprovou dois controles adicionais. Os quatro shards de treino e validação puderam ser abertos pelos hashes. O conjunto de teste ficou representado no inventário pelo SHA-256, sem shard de teste. Inverter a ordem dos itens manteve o mesmo hash final. A falta de aprovação impediu a publicação do diretório. Total M3: 35 testes aprovados em CPU.

A abertura do pacote preparado exige o SHA-256 esperado e verifica o inventário do corpus, a identidade do treino e o tokenizer congelado. A API só oferece shards byte e BPE de treino e validação. Adulterações de prepared.json, corpus.json e tokenizer.json foram rejeitadas em três controles adicionais. A suíte M3 em CPU totalizou 38 aprovações.

A variante reproduzível do benchmark L4 passou por um smoke de três passos medidos em CPU com o A-Nano-Byte do ZIP canônico. A execução em GPU exige uma L4 ativa e usa 100 passos após cinco de aquecimento. Os dados de CPU demonstram a leitura do ZIP, o treinamento sintético e a emissão das métricas. GPU, AMP CUDA e backend eficiente permanecem pendentes no benchmark longo. [Smoke](m3-l4-benchmark-cpu-smoke.json)

### Colab T4, A-Nano-Byte, 100 passos medidos

Atualização posterior: o fechamento técnico sintético de F3 está registrado em [M3_F3_TECHNICAL_CLOSURE.md](M3_F3_TECHNICAL_CLOSURE.md). O loader integrado concluiu 300 passos medidos na T4; as regressões posteriores totalizaram 258 aprovações, sem falhas ou skips. O JSON bruto foi baixado do Drive e conferido pelo SHA-256. As notas históricas abaixo conservam a sequência das evidências, não representam o estado mais recente.

O runtime foi reconectado com Tesla T4 (7.5). A cópia do ZIP DEV9 a partir do Drive montado teve 358935 bytes e SHA-256 canônico. Um primeiro disparo parou na checagem de dispositivo da célula preparada para L4. A célula de T4 usou dados sintéticos, batch 4, contexto 128, FP16 AMP e `EFFICIENT_ATTENTION` forçado com cinco passos de aquecimento e 100 medidos. A saída registrou 31,015 ms de mediana, 16.283,9 tokens/s, 0,094 ms de transferência H2D mediana, 240.202.752 bytes de pico de VRAM alocada e zero reduções de escala nos passos medidos. Perdas e pesos foram finitos.

A medição curta usa batches sintéticos em memória fixada. Para comparar com o perfil histórico de T4 ou fechar M3-F3, repetir com as dimensões equivalentes do protocolo e com o caminho mmap integrado. O registro de L4 continua sendo um preflight de atenção. [Resultado T4](m3-colab-t4-synthetic.json)
