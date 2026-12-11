# THOTH.ai — Minuta de deliberação da Missão 07

**Estado:** aguardando deliberação do responsável.  
**Responsável:** ____________________  
**Data e referência da decisão:** ____________________

## E-07 — Registro do DEV9 no Drive

O pacote privado `M2B_EVIDENCE_PACK_v0.7.0.dev9` está registrado na pasta oficial `07_EXPERIMENTS`. A [errata E-07](../M2B_DEV9_ERRATA_E07_DRIVE_PROVENANCE.md) registra IDs e timestamps. O responsável deve indicar o registro histórico verificável do envio e seu escopo ou decidir expressamente sobre a permanência atual do pacote com a lacuna histórica documentada.

- [ ] Registro histórico anexado e conferido. Referência: ____________________
- [ ] Permanência atual autorizada pelo responsável, com lacuna histórica registrada. Escopo: manutenção do pacote na pasta atual com o acesso vigente.
- [ ] Deliberação adiada ou encaminhada para outra medida. Motivo: ____________________

## Aceite formal do M2-B

O [registro técnico da Missão 06](../../11_DOCUMENTATION/THOTH_M2B_TECHNICAL_CLOSURE_RECORD_v1.0.md) documenta o encerramento aprovado pelo responsável para DEV9. A auditoria Codex acrescenta 220 testes aprovados e a verificação da distribuição. A decisão em aberto desta minuta diz respeito à procedência do envio em E-07 e ao Gate Zero de M3.

## Gate Zero de M3

Registrar a decisão expressa e as referências de `D-008` (direitos e licença por item), `D-019` (regime privado e proprietário) e `D-020` (LGPD e segurança de dados). O [roteiro de M3](../../11_DOCUMENTATION/THOTH_M3_IMPLEMENTATION_ROADMAP_v0.1.md) exige ata, workspace isolado e validações de regressão em M3-F0. A [governança de dados](../../11_DOCUMENTATION/THOTH_M3_DATA_GOVERNANCE_v0.1.md) exige também manifesto de fontes por item antes da aquisição de corpus real.

| Requisito | Decisão, referência e condições |
|---|---|
| D-008 | ____________________ |
| D-019 | ____________________ |
| D-020 | ____________________ |
| Autorização expressa para M3-F0 | ____________________ |

O escopo proposto para a autorização inicial é a preparação de M3-F0 em CPU e a verificação das regressões. A liberação formal depende da ata e dos resultados de M3-F0. Corpus real e treinamento pertencem a etapas posteriores.

## Evidências locais

- [Parecer e metodologia](PARECER_MISSAO_07.md)
- [Suíte acumulada](pytest-full.log)
- [Verificação do pacote](distribution-validation.log)
- [Validação do Git bundle](bundle-validation.log)
- [Benchmark sintético](snapshot-benchmark-codex.json)

