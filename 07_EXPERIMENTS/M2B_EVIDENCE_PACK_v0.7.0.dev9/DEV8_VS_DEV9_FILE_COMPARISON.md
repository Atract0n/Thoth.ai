# THOTH.ai — Comparação Integral de Arquivos `0.7.0.dev8` vs. `0.7.0.dev9`

- **ZIP `0.7.0.dev8`:** `116` membros, `351.154` bytes, SHA-256 `B8E81E01CD44D62C60D41FB78218C5F5EB2BCDDFF69A3FE69019B30460733BBB`
- **ZIP `0.7.0.dev9`:** `117` membros, `358935` bytes, SHA-256 `4256759CC6DD3C14CAB0DB1BFBD6FB4462BEC5EC71E5F5BBDFCC14C6D10486F3`
- **Resumo:** `1` adicionado, `5` modificados, `0` removidos, `111` inalterados byte a byte.
- **Baselines protegidos preservados 100%:** `M1.2` (`49/49`), `M2-A DEV6` (`60/60`), `W+`/`W-` (`witness_fde_1d.py`, `rational_intervals.py`), tokenizadores, modelo neural e pipeline de treinamento **inalterados byte a byte**.

## 1. Arquivos Adicionados (1)

| Caminho | Bytes (`DEV9`) | SHA-256 (`DEV9`) | Justificativa |
| :--- | ---: | :--- | :--- |
| `03_COGNITIVE_ARCHITECTURE/tests/test_dev9_b03r_snapshot_indices.py` | `29494` | `5A950C20D7F4DC10C1FA95F3C944D00BBA231E60DAB4BDBE17B5A160E2556589` | Suíte corretiva `DEV8-B03-R` (`IDX-01`..`IDX-15` + controle E2E) |

## 2. Arquivos Modificados (5)

| Caminho | Bytes `DEV8` → `DEV9` | SHA-256 `DEV8` | SHA-256 `DEV9` | Motivo |
| :--- | :--- | :--- | :--- | :--- |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/__init__.py` | `1992` → `1992` | `DDE88DA844108066ED7B849D6BAEE5FDFCBB637817B97C9381E6897E6F331A47` | `79FAB344C5DBB4C45CC2991D0F6F0D3C983AC074DF60FD111FE3AB0658835347` | Atualização de docstring (`v0.7.0.dev8` → `v0.7.0.dev9`) |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/engine.py` | `30839` → `30839` | `98E55D007F24B10B558179FEA3AAFFE77C080C0D9B5329518AC37873A96B1037` | `C7557298243B7C6F23EEE975D153F8585FC51F8DB1A5FF79B55423D007EAA381` | Atualização de `ENGINE_VERSION` (`0.7.0.dev8` → `0.7.0.dev9`); `CONTRACT_VERSION` mantida em `0.7.0-draft` |
| `03_COGNITIVE_ARCHITECTURE/src/thoth_cognitive/entities.py` | `29422` → `30500` | `1369D37A7035378FEAC006FE1AC42B54428CA50EB44543390D455E9BEC42BDD5` | `F60E8874AA2A76643B6D6F3DCCAF4770FDFF2BCA73CE8DCD4A02727FEED81271` | Única alteração funcional autorizada (`DEV8-B03-R`: `_derive_canonical_indices` + validação canônica exata nos 5 índices secundários) |
| `README.md` | `8396` → `8520` | `D5A0CF602C4CCEE4AA06837781A9E53D0B51946918664DDFD59A55CC70886BF3` | `90145A6D5C7D7ED0DD52804C4FC1875709C003A47ECF11B7C61198FA89BF9DF7` | Atualização de estado para `0.7.0.dev9` preservando todas as asserções históricas de `M2-A` |
| `pyproject.toml` | `4404` → `4506` | `795669CC3D579953FBCC1E26567283F0C166637618D55D424B8D7CDFBE759CFF` | `5173F09F39CF45C6C5C0468ED3DEE7CF1DF6E2D7EF8D7D6EA4E1C039F40D3B48` | Bump de versão (`0.7.0.dev9`) e registro do marker `m2b_dev9`; zero novas dependências |

## 3. Arquivos Removidos (0)

Nenhum arquivo foi removido.
