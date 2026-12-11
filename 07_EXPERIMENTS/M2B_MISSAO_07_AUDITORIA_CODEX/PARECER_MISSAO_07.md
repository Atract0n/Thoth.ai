# THOTH.ai — Parecer parcial da Missão 07

**Auditoria Codex · 10/12/2026 · M2-B DEV9**

## Integridade e proveniência

Os SHA-256 dos 14 itens locais cobertos pelo manifesto DEV9 corresponderam aos valores declarados. A árvore de origem usada na reprodução Codex foi extraída do ZIP verificado em diretório temporário. A comparação com DEV8 e a reprodução inversa de 13 falhas permanecem registradas na auditoria anterior.

O repositório local `_M2B_DEV9_WORKSPACE` contém os dois commits citados no manifesto. `git merge-base --is-ancestor ae174bae6c765bb45497ee2be43ffdc6f3311c42 d80297d5324d9a7beafe91eb56537e539d60a75c` retornou 0. O ZIP permanece um artefato de distribuição sem histórico Git.

## Reprodução independente da suíte acumulada

**220 de 220 aprovados em 303,06 s**, com zero falhas, erros ou skips. O código foi extraído do ZIP DEV9 verificado. A execução ocorreu em Windows x64, Python 3.15.1 e PyTorch 2.15.0+cpu, com CUDA indisponível e `OMP_NUM_THREADS=2` e `MKL_NUM_THREADS=2`. Foi usado um venv temporário com acesso ao PyTorch CPU já instalado, com as dependências do lockfile Windows do núcleo e os requisitos neurais `psutil==7.2.2`, `numpy==2.5.5` e `safetensors==0.8.0`. O `pip check` passou. A tentativa inicial parou na coleta pela ausência de `psutil`. A execução concluída partiu do mesmo ZIP e rodou a suíte inteira com a dependência instalada.

Comando a partir da raiz extraída: `python -m pytest --junitxml=<diretório-da-auditoria>/pytest-full.xml`.

Evidências: [log pytest](pytest-full.log), [JUnit XML](pytest-full.xml) e [dependências do ambiente](pip-freeze.txt).

SHA-256 do log: "1F025E077A057562F3A360EA3075A48D516D4428937D5976829CFE3ED494024A".

## Oráculos matemáticos

O relatório oficial registra 8.700 ensaios com independência algorítmica e 2.500 com independência integral de implementação, totalizando 11.200 e zero divergências. A contagem considera cada conjunto determinístico uma vez. Fonte: [oracle_results_m2b_dev9.json](https://drive.google.com/file/d/1nxEUhpwWY9E1qDtRZq6Z4UCO9O3oeUZa/view?usp=drivesdk).

## Benchmark de snapshots

O relatório oficial mede 25, 100 e 250 proposições, com o mesmo número de claims e evidências por cenário. Em 250 proposições registra 33,8608 ms e 237,35 KiB de pico rastreado para construção em memória, mais 190,8737 ms e 1.392,2 KiB para carregamento SQLite em modo somente leitura. O script gerador não foi localizado no pacote ou na árvore Git auditada. A observação anterior com 10.000 claims e 10.000 evidências é uma medição sintética de outro cenário. Fonte: [snapshot_integrity_benchmark_dev9.json](https://drive.google.com/file/d/1QFDGL_IES-yOyHRZUs7MOnLHl_WvVsmA/view?usp=drivesdk).

## Decisão de governança

A [minuta E-07](../M2B_DEV9_ERRATA_E07_DRIVE_PROVENANCE.md) documenta os metadados verificados no Drive. O responsável, o método de inclusão e a autorização histórica seguem pendentes de evidência ou deliberação formal sobre a lacuna. O registro da Missão 06 documenta o aceite formal de M2-B. A deliberação específica sobre E-07 e a liberação do Gate Zero de M3 permanecem pendentes. A auditoria usou leitura no Drive e gravou sua documentação local fora dos baselines.


## Verificações de distribuição e preservação Git

O [verificador de distribuição](verify_distribution.py) conferiu 14 hashes externos, 117 membros do ZIP, 59 membros do wheel, 59 entradas do RECORD e os bytes dos 54 arquivos distribuídos. Para a origem de cada arquivo do wheel, foi usado o mapeamento de pacotes do pyproject.toml dentro do ZIP. O delta contra o ZIP DEV8 verificado foi de 1 arquivo adicionado, 5 modificados, 0 removidos e 111 preservados. [Log de distribuição](distribution-validation.log)

O [bundle Git](DEV9.bundle) foi clonado com checkout explícito de main e passou em git fsck --full. A clonagem confirmou HEAD d80297d5324d9a7beafe91eb56537e539d60a75c e sua ancestralidade em relação ao commit DEV8. [Log do bundle](bundle-validation.log)

## Parecer para decisão do responsável

O [registro técnico da Missão 06](../../11_DOCUMENTATION/THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0.md) documenta a aprovação humana do encerramento de M2-B e autoriza a preparação documental e científica de M3. E-07 registra uma lacuna de procedência histórica do envio. A evidência funcional inclui 220 de 220 testes em CPU e a identidade da distribuição auditada. Recomenda-se preservar o bundle no acervo privado e solicitar o script gerador, os parâmetros e o ambiente do benchmark histórico para permitir reprodução quantitativa.

O roteiro de M3 exige uma ata expressa do responsável para D-008, D-019 e D-020, além do workspace isolado e das regressões do M3-F0. A decisão sobre a permanência do DEV9 no Drive e a aprovação de M3-F0 têm escopos próprios. Se a autorização histórica não estiver disponível, a decisão sobre E-07 pode registrar a lacuna e deliberar, com data e escopo, sobre a permanência do pacote. O status do Gate Zero depende dessa decisão e da ata exigida pelo roteiro.

## Benchmark sintético independente do Codex

O [script](benchmark_snapshots.py) verifica o SHA-256 do ZIP DEV9 e executa os dois caminhos de produção sobre a mesma projeção sintética. Para cada tamanho, verificou-se a igualdade integral dos snapshots carregados e construídos. A latência é a mediana de sete amostras após um aquecimento, com a construção da projeção excluída. O pico de alocação Python foi medido em execução separada com tracemalloc. A leitura SQLite usa uma conexão aquecida em modo somente leitura.

| Proposições, claims e evidências de cada tipo | Construção em memória | Leitura SQLite | Pico Python da construção | Pico Python da leitura |
|---:|---:|---:|---:|---:|
| 25 | 0,197 ms | 2,446 ms | 32,55 KiB | 119,59 KiB |
| 100 | 0,527 ms | 8,268 ms | 105,71 KiB | 381,01 KiB |
| 250 | 1,097 ms | 19,573 ms | 215,30 KiB | 851,47 KiB |
| 10.000 | 90,197 ms | 905,438 ms | 7.686,56 KiB | 27.762,71 KiB |

As medições cobrem uma fonte, uma claim afirmativa e uma evidência de apoio por proposição, com os demais tipos de entidades vazios. O cenário e a instrumentação têm metodologia própria. Comparações quantitativas com o benchmark histórico exigem o gerador e os parâmetros originais. [Amostras e ambiente](snapshot-benchmark-codex.json)


## Reprodução independente do wheel fora do checkout

O wheel DEV9 foi instalado em venv Windows isolado, Python 3.15.1, com o lockfile Windows do núcleo e sem PyTorch. Foram extraídos apenas os testes das três áreas não neurais e o lockfile. A suíte executou de outro diretório com Python em modo isolado. O smoke test confirmou importação em site-packages, versão 0.7.0.dev9, contrato 0.7.0-draft, esquema SQLite presente e PyTorch indisponível.

A execução coletou 172 testes. O resultado foi **170 aprovados e 2 skips esperados** em 72,24 s. Os skips foram o teste de lockfiles no checkout e o teste que depende do diretório de scripts. As 53 advertências foram de marcas pytest desconhecidas na execução sem a configuração do checkout. O resultado reproduz a contagem e os motivos registrados no log canônico Linux e na errata E-01. [Smoke](dev9-wheel-smoke.log) · [Pytest](dev9-wheel-outside-checkout.log)
