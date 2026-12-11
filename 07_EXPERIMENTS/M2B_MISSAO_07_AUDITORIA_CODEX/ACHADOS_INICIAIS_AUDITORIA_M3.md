# THOTH.ai — Achados iniciais da auditoria documental de M3

A Missão 06 autorizou a preparação documental e científica de M3. A verificação local confirmou os tamanhos e SHA-256 das 12 entradas do manifesto, incluindo os oito documentos e quatro artefatos preservados. [Log de validação](mission06-manifest-validation.log)

| Achado | Evidência | Recomendação |
|---|---|---|
| M3-F2 mistura vedação ao acesso de validação com entregáveis que usam validação | A mesma linha exige shards e baselines em val e registra zero acesso a val/test | Proibir val/test durante o ajuste do tokenizador. Depois de congelá-lo por hash, permitir transformação e avaliação em val. Preservar o lacre de test. |
| Selagem binária de test precede a definição do tokenizador no roteiro | M3-F1 exige test.bin e M3-F2 é o primeiro treino de Byte-Level BPE | Definir o formato exato da evidência de M3-F1. Selar documentos e bytes brutos em F1. Se o test.bin for específico do tokenizador, definir a geração controlada segundo a política de lacre e o ponto de congelamento. |
| EXP-N4 exige 100 passos com micro-piloto estimado em 62 passos por época | O plano prevê pausa após 50 e retomada até 99 | Fixar uma segunda passagem determinística, definir a política de batch parcial e persistir época e cursor. Comparar o controle e a retomada sobre a mesma sequência de 100 batches. |
| Critérios numéricos de aceite admitem interpretações distintas | EXP-N3 exige superar claramente o unigrama e EXP-N4 menciona tolerância CUDA documentada | Fixar margem de BPB, denominador em bytes, limites absolutos/relativos de divergência e janelas de monitoramento antes dos ensaios. |

Fontes: [Roteiro](../../11_DOCUMENTATION/THOTH_M3_IMPLEMENTATION_ROADMAP_v0.1.md), [governança](../../11_DOCUMENTATION/THOTH_M3_DATA_GOVERNANCE_v0.1.md), [plano de treino](../../11_DOCUMENTATION/THOTH_M3_TRAINING_AND_COMPUTE_PLAN_v0.1.md) e [matriz experimental](../../11_DOCUMENTATION/THOTH_M3_EXPERIMENT_MATRIX_v0.1.md).

G-M3-01 consta como atendido pelo encerramento dos marcos anteriores. G-M3-02 está em revisão documental. G-M3-03 e G-M3-04 requerem as deliberações expressas especificadas no plano. [Especificação](../../11_DOCUMENTATION/THOTH_M3_PLANNING_SPEC_v0.1-draft.md)
