# Checkpoints fora da GPU

Configure um remote rclone chamado `thothdrive` na nova GPU, autenticado na conta Google Drive do responsável. O token fica no arquivo privado do rclone, nunca no GitHub. A conexão Drive do aplicativo não configura automaticamente a autenticação do servidor.

O treinador agora exige `--backup-remote`. Antes do primeiro passo grava e verifica um backup inicial externo. Em cada checkpoint periódico e parada limpa, envia um ZIP com pesos, otimizador, scaler, RNG, cursor e manifesto, baixa o ZIP e compara SHA256. Só após verificar publica `LATEST_BACKUP.json`. Falhas interrompem a execução. A perda possível é o trabalho desde o último backup externo confirmado. Os arquivos remotos não são apagados automaticamente; monitore a quota.

Exemplo após configurar o remote:

```bash
rclone mkdir thothdrive:THOTH_CHECKPOINTS/rtx4090-run-001
export THOTH_BACKUP_REMOTE=thothdrive:THOTH_CHECKPOINTS/rtx4090-run-001
```

Passe `--backup-remote "$THOTH_BACKUP_REMOTE"` ao treinador. O script de reinício exige essa variável antes de parar qualquer processo.

## Recuperação em nova GPU

1. Configure rclone e copie `LATEST_BACKUP.json` do diretório remoto.
2. Leia o campo `archive`, baixe esse arquivo e confira o SHA256 contra o recibo.
3. Extraia em um diretório novo de checkpoints. O ZIP contém `LATEST.json` e sua geração completa.
4. Recrie o mesmo corpus e confirme o digest do dataset registrado no checkpoint. Copie os checkpoints para o run-dir desejado e execute o treinador com a mesma arquitetura e topologia CUDA.
5. Confirme START com o passo recuperado e TRAIN_STEP crescente, seguido de REMOTE_BACKUP_VERIFIED.

Não existe recuperação dos pesos da instância destruída demonstrada. Este mecanismo protege as novas execuções depois de configurado e validado no servidor. A sintaxe Python foi verificada localmente; transferência real para Drive e recuperação ponta a ponta ainda precisam de validação.

## Intervalo de 30 minutos

`--backup-every-seconds 1800` verifica o prazo nos checkpoints locais periódicos. O envio ocorre no primeiro checkpoint após vencer o intervalo; não é uma garantia de relógio exata. Um envio inicial é obrigatório antes do primeiro passo de uma execução nova; a parada limpa força outro envio. Destruição abrupta pode perder o progresso desde o último backup externo confirmado, incluindo o tempo de transferência em andamento. Os logs REMOTE_BACKUP_START e REMOTE_BACKUP_VERIFIED registram o passo e a confirmação.
