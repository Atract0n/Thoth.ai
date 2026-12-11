# M3 — Implementação isolada em CPU

Este diretório reúne os componentes autorizados para dados sintéticos. O checkout deriva de DEV9 em `d80297d5324d9a7beafe91eb56537e539d60a75c` na branch `m3/cpu-synthetic`.

- `byte_bpe.py` ajusta BPE de bytes deterministicamente a partir de um array JSON de treino em NFC. A saída registra o SHA-256 dos bytes de treino. `ByteBPE.load` exige o SHA-256 do artefato e do treino. O tamanho configurado é o teto de vocabulário. O ajuste encerra antes do teto se os dados esgotarem as fusões.
- `token_shard.py` publica shards novos como `uint16` little-endian e offsets `uint64`; a leitura mapeia os tokens em modo somente leitura após conferir o manifesto. O modo `packed` preserva EOS entre documentos. O modo `document` evita alvos que cruzem fronteiras e exclui padding da perda. O cursor liga a posição ao digest do manifesto, à largura e à política de janelas.
- `cpu_checkpoint.py` grava estado de modelo, otimizador, scheduler, scaler, RNG CPU e cursor como JSON e safetensors. A geração é publicada localmente antes de trocar o ponteiro. O leitor verifica hashes e retorna o estado para o chamador antes de aplicar aos objetos de treino. O protocolo pressupõe um publicador e um filesystem local.

Na raiz do checkout, execute `python -m pytest 06_TRAINING/m3/tests` em um ambiente com os requisitos de testes do núcleo, NumPy, PyTorch CPU e safetensors. Os testes criam os shards e checkpoints em diretórios temporários.

A autorização posterior do responsável inclui ensaios sintéticos no Colab e preservação das evidências no Drive. A validação com corpus real continua dependente de sua governança por item. A referência BPE ainda deve ser medida no tamanho de corpus previsto. O checkpoint atual copia tensores para CPU e requer avaliação de memória com o modelo e o otimizador completos.

## Retomada e Colab

`run_resume_cpu.py` reproduz a retomada com A-Nano-Byte, shards sintéticos, checkpoint após 50 passos e comparação exata até o passo 100. Na raiz do workspace, inclua `02_NEURAL_MODEL/src` no PYTHONPATH e execute `python 06_TRAINING/m3/run_resume_cpu.py`.

`colab_t4_preflight.ipynb` verifica o runtime T4 e prepara uma medição do baseline sintético DEV9 com o profiler F-09, após conferir o SHA-256 do ZIP canônico. As células foram verificadas sintaticamente. Os resultados T4 dependem de uma sessão Colab ativa.

`benchmark_shard_t4.py --output resultado.json` executa A-Nano-Byte na Tesla T4 com TokenShard, batch efetivo 32, contexto 512 e workers 0, 1 e 2. Mede 100 passos após cinco de aquecimento por configuração, verifica identidade dos lotes e registra eventos CUDA, FLOPs reconciliados e F-09. `--cpu-smoke` usa dimensões menores para verificar o fluxo. Execute como script para permitir workers spawn. O arquivo de saída deve ser novo. A execução de 10/12/2026 concluiu os três caminhos na T4; os relatórios e hashes estão na pasta de evidências da Missão 07, no projeto principal.

### Validador do manifesto de corpus

`corpus_manifest.py` verifica identidade, aprovação externa por item, licença e referência de evidência, timestamp UTC, atestado de revisão PII, hashes de material bruto e limpo, divisão por documento e duplicatas exatas. O validador confere registros de aprovação fornecidos ao processo. A validação integra o índice exato de 5-gramas para detectar quase-duplicatas entre splits. A revisão jurídica e a avaliação do conteúdo pertencem a verificações próprias.


`prepare_shards.py` integra a validação do manifesto com ajuste do BPE exclusivamente em treino e geração de shards byte e BPE para treino e validação. O conjunto de teste fica representado somente no inventário pelo hash do documento. O manifesto de saída vincula corpus, tokenizer, payload de treino, tamanhos de vocabulário e os quatro shards. A publicação local ocorre após verificação e gravação completas.


## Regra de execução e logs

Todo comando de treino deve usar `run_resume_rtx4090.py` com `--log-file` apontando para um arquivo novo. O runner grava e espelha stdout/stderr, configuração e ambiente, timestamps UTC de início/fim, métricas `TRAIN_STEP` por etapa, traceback em falha e estado final `PASS`/`FAIL`. Resultados e logs são separados; não reutilize caminhos existentes. Este ensaio é exclusivamente sintético.
