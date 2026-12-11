# THOTH.ai — Errata complementar E-07 sobre o registro do DEV9 no Google Drive

**Missão 07 · 10/12/2026 · Minuta local para revisão**

A matriz canônica registra que a sincronização do DEV9 não foi executada “nesta missão”, que houve zero uploads e que se aguardava autorização expressa posterior. Em consulta de leitura em 10/12/2026, o Codex verificou a presença do pacote em [07_EXPERIMENTS](https://drive.google.com/drive/folders/1dgnNSeTU8dL2aDYe6BF7pKDHVHTi1Wc_). A declaração da matriz se refere ao escopo daquela missão. O momento de criação dos itens no Drive confirma sua presença e a ordem dos registros em nuvem. O momento de redação da declaração e a relação do envio com a execução da missão permanecem indeterminados.

| Item | ID no Google Drive | `createdTime` (UTC) |
|---|---|---|
| Pasta DEV9 | `1lHuvxe91J5kEo0w98dyl6FdaybXFCLQt` | `2026-12-09T18:24:38.509Z` |
| ZIP DEV9 | `19Wm86xOdbDRD1dfe_W8k4BhbYHEJGjrd` | `2026-12-09T18:26:27.599Z` |
| Wheel DEV9 | `1SugZC9IHIKzm9-8XYZxPq3aAPg9LuHcl` | `2026-12-09T18:26:31.677Z` |
| Manifesto SHA-256 | `165gTdSbGNbidm8F9leZ1EB82-4HVh_vv` | `2026-12-09T18:26:34.930Z` |
| Matriz final | `10SDhw13kAwxi7tf0UQqjH0CvyeSipPCu` | `2026-12-09T18:26:59.573Z` |

O conector retornou `shared=false` para a pasta e os itens da tabela. A matriz foi registrada 31,974 s depois do ZIP e 24,643 s depois do manifesto. [Pasta DEV9](https://drive.google.com/drive/folders/1lHuvxe91J5kEo0w98dyl6FdaybXFCLQt)

**Pendência de governança.** A consulta e a busca nominal disponibilizadas pelo conector não identificaram registro de atividade que atribuísse o envio a um responsável nem autorização expressa para essa operação. Para fechar E-07, vincular o registro verificável de inclusão e a autorização, com responsável, data e escopo. Caso o registro histórico não possa ser recuperado, documentar a lacuna e obter deliberação formal sobre a permanência do pacote no Drive. Uma deliberação posterior terá sua própria data e escopo.

**Evidência complementar.** Os SHA-256 dos 14 itens locais listados no manifesto correspondem aos valores declarados. No repositório local `_M2B_DEV9_WORKSPACE`, `git merge-base --is-ancestor` retornou 0 para `ae174bae6c765bb45497ee2be43ffdc6f3311c42` como ancestral de `d80297d5324d9a7beafe91eb56537e539d60a75c`. Essa verificação usa o histórico local.

A minuta é complementar aos baselines DEV8 e DEV9. O [registro de encerramento da Missão 06](../11_DOCUMENTATION/THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0.md) documenta o aceite formal do M2-B e a autorização de preparação documental e científica de M3. A procedência do envio e a liberação do Gate Zero permanecem pendentes.

