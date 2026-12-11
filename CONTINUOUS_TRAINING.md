# Treino contínuo M3

O código está em `_M3_WORKSPACE/06_TRAINING/m3/train_continuous.py`.
Requer Linux, CUDA e um dataset produzido por `prepare_shards.py`, com `prepared.json` e shards de treino e validação. O repositório não contém corpus real.

Na GPU, depois de fornecer o diretório do dataset:

```bash
cd ~/thoth-ai
git pull --ff-only origin main
cd _M3_WORKSPACE
DATASET=/caminho/para/dataset
SHA=$(sha256sum "$DATASET/prepared.json" | cut -d ' ' -f1)
RUN="$HOME/thoth-continuous"
mkdir -p "$RUN"
nohup /home/ubuntu/venvs/thoth-m3-4090/bin/python -u 06_TRAINING/m3/train_continuous.py --dataset "$DATASET" --dataset-sha256 "$SHA" --run-dir "$RUN" --checkpoint-every 100 --max-steps 0 >> "$RUN/console.log" 2>&1 < /dev/null &
echo $! > "$RUN/pid"
tail -F "$RUN/train.jsonl"
```

`max-steps 0` repete épocas até receber sinal de parada. Não atualiza o corpus automaticamente. Para parar com checkpoint final: `kill -TERM "$(cat ~/thoth-continuous/pid)"`. Repita o comando com o mesmo diretório de execução para retomar. Um lock impede dois treinadores simultâneos nesse diretório. Cada checkpoint cria uma geração imutável; monitore o espaço em disco. O treinador ainda precisa de validação de execução CUDA com corpus real antes de uso prolongado.
