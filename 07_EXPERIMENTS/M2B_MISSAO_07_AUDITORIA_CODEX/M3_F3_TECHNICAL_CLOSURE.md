# Fechamento técnico M3-F3 — escopo sintético

Data: 10/12/2026. Status: critérios técnicos de I/O e regressões satisfeitos no escopo sintético autorizado. Este registro não aprova o corpus real nem substitui os gates por item de F0/F1/F2.

## Verificações

| Requisito | Evidência verificada |
|---|---|
| Loader mmap integrado | TokenShard.batches_from no runner preservado em m3-integrated-io-runner.zip; igualdade dos 105 lotes entre workers 0/1/2, incluindo aquecimento. |
| T4, batch 32, contexto 512, 100 passos | m3-integrated-io-t4-raw.json contém 100 amostras por worker, 300 no total, Tesla T4 e backend efficient. |
| Preparação inferior a 15% | Frações recalculadas: 0,425001%, 0,110159%, 0,117463%. |
| F-09 e ausência de OOM | Monitores passaram nas três configurações; nenhuma violação ou erro OOM reportado; execução atingiu a gravação final. |
| Telemetria e parâmetros | Eventos CUDA H2D, forward/backward e otimizador; 10.721.664 parâmetros reconciliados; tokens/s, bytes lógicos/s e MFU aproximado recalculados a partir das amostras. |
| Comparação com gerador | Ensaio pareado anterior com mesmos tokens Markov: 1686,012 ms/passo no gerador e 229,792 ms no numpy.memmap. Runner integrado: 218,543–228,900 ms/passo. O histórico DEV6 (~1634 ms, MFU 1,36%) é referência contextual; diferenças de runner e distribuição impedem atribuir um ganho causal exato ao resultado integrado. |
| Regressões locais | m3-f3-regressions.log e XML: 258 aprovados em 375,35 s; 220 herdados e 38 M3; zero falhas, erros e skips. |
| Baselines preservados | 49 protegidos M1.2, 60 DEV6; todos os 117 membros originais DEV9 idênticos ao checkout após as regressões. |
| Identidade da evidência bruta | JSON de 101443 bytes baixado do Drive, SHA-256 44a69683afe3587d55eb612807149df8d95d198e25223114769c91e1485cc47b. |

O verificador verify_m3_f3_results.py reconcilia métricas e limiares a partir do arquivo bruto. Ele não transforma afirmações de runtime em prova externa de hardware; a observação do Colab, o código preservado e os registros de execução complementam a evidência.

## Decisão e limites

O gargalo de preparação foi removido no ensaio sintético medido. A telemetria registra cache aquecido, espera do consumidor e bytes lógicos uint16, não tráfego físico de disco ou bytes de texto PT-BR. Uma rodada em ordem fixa não decide o número ótimo de workers. Manter workers=0 como configuração simples de referência e medir novamente sob a carga final antes de otimizar essa escolha.

Os arquivos originais da preparação e os pacotes canônicos continuam intactos. O código adicional permanece em 06_TRAINING/m3 no workspace isolado. Não houve treinamento sobre corpus real.

Próxima verificação técnica: EXP-N4 sintético na T4, com checkpoint após o passo 50, cópia verificada no Drive, restauração de modelo/otimizador/scheduler/scaler/RNG/cursor e comparação dos passos 50–99. O piloto PT-BR de F4 continua dependente de corpus e tokenizador aprovados; um ensaio sintético de retomada não o substitui.

Evidência remota: https://drive.google.com/drive/folders/1_R6GMI_3QhqmS78Xyn3GLQjI8XTU0b1R
