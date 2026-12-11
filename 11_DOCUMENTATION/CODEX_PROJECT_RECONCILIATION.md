# Reconciliação do projeto THOTH — 11/12/2026

## Escopo e evidência

O inventário `CODEX_DOCUMENT_INVENTORY.json` registra 43 documentos de 00_FOUNDATION, 01_RESEARCH, 11_DOCUMENTATION e da especificação consolidada REV7.1, com hashes e seções. Extração e inventário não equivalem a auditoria semântica integral de todas as versões históricas. Estados antigos de planejamento precisam ser interpretados junto aos registros posteriores de fechamento, nunca como descrição automática do código atual.

## Objetivo completo

A fundação define dois pilares próprios: neural iniciado com pesos aleatórios; cognitivo para afirmações, evidências, contradições, inferência e revisão. Memória e orquestrador integram os pilares por contratos explícitos, com proveniência, histórico e escrita controlada. A missão geral não restringe permanentemente o sistema a um idioma. O piloto M3 é especificamente PT-BR; não há plano multilíngue aprovado identificado nesta revisão.

## Execução observada

O log fornecido pelo responsável confirma treino A-Nano-Byte em corpus Wikipedia PT, avanço até passo 1532, checkpoint no passo 1500 e validação parcial de 65536 tokens com loss 1.6299456432461739. Isso comprova execução naquele instante, não disponibilidade atual do processo nem retomada independente desse novo treinador.

## Divergências a resolver

- Wikipedia PT está excluída do piloto documental v0.1. A autorização posterior para escolher uma fonte e executar treino contínuo não deve ser descrita como revisão jurídica específica ou fechamento formal dos gates. Esta execução permanece experimental e seus checkpoints não são releases.
- O corpus atual tem aproximadamente 33 MB de treino em bytes e usa repetição ilimitada, conforme solicitação posterior do responsável. Não corresponde ao piloto científico documentado de 1M–5M tokens e épocas monitoradas.
- Só A-Nano-Byte está treinando. Comparação com Subword, BPB, referência unigrama, seeds e decisão de escala continuam pendentes.
- O otimizador usa defaults AdamW, LR constante e batch 8; diferem do protocolo M3 de betas, exclusão de decay, warmup/cosseno e batch efetivo 32.
- Avaliação atual usa apenas as primeiras 16 batches de validação; não é avaliação integral. Não existe early stopping implementado.
- O treinador contínuo não incorpora o monitor RAM F-09, backup persistente externo verificado ou teste de retomada específico de corpus real. O PASS sintético não prova esses itens no novo treinador.
- Triagem PII é automática e limitada; não houve a amostragem manual documentada de pelo menos 50 documentos. Isolamento exato por hash e limiar Jaccard de 5-gramas passou; cobertura de todas as exigências de contaminação não está demonstrada.
- O treinamento atual não treina nem integra memória, cognitivo ou orquestrador. Integração é trabalho de M5, após os critérios de M4.

## Sequência correta para o sistema completo

1. Preservar logs, configuração, identidade do dataset e checkpoints experimentais atuais; coletar estado vivo e métricas antes de decidir qualquer reinício.
2. Resolver corpus e protocolo em registro explícito, preservando documentos e baselines históricos. Não chamar o experimento atual de aceite M3.
3. Completar e testar controles de treino, avaliação integral, comparação neural e retomada em corpus real, com orçamento registrado.
4. Executar avaliação congelada e decisão de escala M4 antes de alegar generalização ou promover tamanho de modelo.
5. Integrar neural, cognitivo, memória e orquestrador por contratos; validar os cenários de integração M5.
6. Auditoria independente M6 antes de release.

## Limites atuais

Nenhuma modificação remota ou parada de treino foi executada nesta revisão. Não há autenticação SSH funcional disponível ao agente; o último teste foi recusado. O responsável opera o terminal remoto. A suíte local de componentes do pipeline registrou 40 testes aprovados; não cobre o novo treinador contínuo em CUDA.

## Complemento histórico

O inventário histórico ampliado cobre 96 documentos em 10 diretórios (fundação, pesquisa, documentação e sete cópias de revisão), com 1.630.155 caracteres extraídos. Isso comprova cobertura de extração e rastreabilidade; não significa que todas as afirmações foram auditadas ou reproduzidas.

Os registros de fechamento M2-A e M2-B declaram aceites técnicos históricos DEV6 e DEV9, respectivamente. Ambos mantêm 0.7.0-draft e distinguem fechamento técnico de autorização de fases futuras. As instruções posteriores do responsável nesta conversa autorizam publicação, implementação e treino contínuo; devem ser preservadas como mudança de orientação, sem reescrever o conteúdo histórico como se já autorizasse essas ações.

Os registros de fechamento também mencionam pareceres independentes com slots de arquivamento reservados. A presença desses registros não substitui os próprios pareceres e logs; sua cadeia documental ainda exige conferência dos artefatos citados. O projeto completo não deve ser declarado concluído a partir do treino neural ou de uma lista de testes de componentes.
