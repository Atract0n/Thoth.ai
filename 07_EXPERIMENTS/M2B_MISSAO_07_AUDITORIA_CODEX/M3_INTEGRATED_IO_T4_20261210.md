# TokenShard integrado na T4 — 10/12/2026

Executado `benchmark_shard_t4.py` em subprocesso no Colab fornecido pelo responsável, após verificação do ZIP DEV9 e do pacote adicional. O smoke CPU executou três passos por configuração no Colab antes do ensaio T4. O smoke local Windows foi impedido pelo precheck F-09, com apenas 0,7139 GiB livres contra reserva de 1,5 GiB. A proteção foi preservada.

## Configuração e resultados

Tesla T4, PyTorch 2.14.1+cu130, CUDA 13.0. A-Nano-Byte, batch efetivo 32, microbatch 8, contexto 512, FP16 AMP, backend efficient forçado, AdamW lr=1e-4. Cinco passos de aquecimento e 100 medidos por configuração. Seeds 42 para modelo e 20261210 para dados uniformes sintéticos. Shard uint16 aberto com TokenShard e batches_from. DataLoader com spawn para workers 1 e 2. Cache aquecido. Manifesto do shard `94ee73d756048bef19b87a1f55364fcb7e8ba36cf9421646d61a30f1207bb3c5`.

| Métrica | Workers 0 | Workers 1 | Workers 2 |
|---|---:|---:|---:|
| Mediana passo ms | 228,900 | 222,148 | 218,543 |
| Mediana preparação ms | 0,963145 | 0,257701 | 0,269568 |
| Mediana H2D ms | 0,080768 | 0,097440 | 0,108608 |
| Mediana forward/backward ms | 223,069 | 217,095 | 213,465 |
| Mediana otimizador ms | 4,58224 | 4,61128 | 4,61680 |
| Fração preparação | 0,425001% | 0,110159% | 0,117463% |
| Tokens/s | 71629,845 | 73314,934 | 74978,095 |
| Bytes lógicos do shard/s | 143259,691 | 146629,869 | 149956,190 |
| MFU aproximado | 7,8658% | 8,0509% | 8,2335% |
| Pico VRAM alocada bytes | 801577984 | 798432256 | 798432256 |
| Startup até primeiro lote ms | 20,227 | 1919,098 | 1972,631 |
| Passos pulados medidos | 0 | 0 | 0 |
| F-09 passed | true | true | true |

Os 105 hashes de pares input/target coincidiram entre configurações, incluindo aquecimento. Cursores e ordem foram verificados por passo; todas as posições tiveram máscara válida. Pesos e perdas finitos. Nenhum erro OOM ou fallback reportado. O modelo reconciliou 10.721.664 parâmetros totais, 4.992 RMSNorm e 10.716.672 matmul. FLOPs úteis por passo: 1.169.455.841.280, convenção causal 6x. MFU usa referência 65 TFLOPS e não equivale a ocupação física da GPU.

Tempos GPU usam eventos CUDA nos limites H2D, forward/backward e otimizador. Incluem eventuais intervalos de alimentação da fila e checks cooperativos entre esses limites. Preparação mede espera do consumidor, incluindo dequeue e pinning visível; com workers, processamento pode ocorrer antecipadamente. Bytes/s são volume lógico uint16 consumido, não tráfego físico de disco. RSS é do processo principal; o limite global de RAM inclui o ambiente e workers.

## Evidência e limites

Pasta Drive `Thoth.ai/07_EXPERIMENTS/M3_SYNTHETIC_CODEX/integrated-thoth-integrated-io-daow0dg9`.

- `t4.json`, 300 amostras: `44a69683afe3587d55eb612807149df8d95d198e25223114769c91e1485cc47b`.
- `cpu-smoke.json`: `c7bdf5592c72c5dc266e1409b9cf938cbbe46a59af7d95e2c6a389731b183943`.
- `m3-integrated-io-runner.zip`: `91c4ce13512d3e4ad378558b512bccb65597770086ff288ae7969144af8635d2`.
- `runner-manifest.json`: `3308d25ed803ffa571560bb60e19280c3ee4478325f25908ecfdd4fa0e38fe9b`.

O notebook confirmou gravação dos resultados e de results-manifest.json. O pacote contém o loader e o benchmark adicionais, sem modificar o ZIP canônico. O arquivo bruto T4 ainda não foi materializado localmente.

O limiar de I/O foi satisfeito pelo loader integrado nas três configurações. A comparação usa ordem fixa 0, 1, 2 e uma rodada; não prova superioridade de dois workers. Os dados uniformes e este runner diferem do gerador Markov histórico; usar o ensaio pareado anterior para avaliar esse gargalo. Não declarar ganho causal exato frente ao DEV6 a partir destes números. As regressões locais existentes continuam válidas para os componentes anteriores; execução atual da suíte completa e verificação final de baselines devem integrar o fechamento formal de F3. Corpus real e treinamento M3 completo continuam fora deste ensaio.
