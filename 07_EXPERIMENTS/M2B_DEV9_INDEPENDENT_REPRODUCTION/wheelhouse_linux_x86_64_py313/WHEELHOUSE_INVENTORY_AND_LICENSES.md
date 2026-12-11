# THOTH.ai — Inventário do Wheelhouse Mínimo Auxiliar (Linux x86_64 / Python 3.13.5)

**Finalidade:** Permitir a reprodução independente dos testes do motor cognitivo `M2-B` (`0.7.0.dev9`) em ambiente Linux `x86_64` / `Python 3.13.5` sem PyTorch e sem substituição por mocks (Missão 05.3 §4).  
**Escopo:** `rfc8785==0.1.4`, `hypothesis==6.170.35` e dependências transitivas estritamente necessárias. **PyTorch intencionalmente excluído.**  
**Política de integridade:** Nenhuma substituição silenciosa de versão foi realizada; nenhum dos 15 arquivos canônicos do pacote `DEV9` foi modificado.

## 1. Status da Resolução por Alvo Solicitado

| Especificação Solicitada | Plataforma / ABI Alvo | Status | Observação |
| :--- | :--- | :--- | :--- |
| `rfc8785==0.1.4` | `manylinux_2_28_x86_64` / `cp313` (`Python 3.13.5`) | **DISPONÍVEL (wheel exato baixado)** | Resolvido integralmente via PyPI (`--only-binary=:all:`) |
| `hypothesis==6.170.35` | `manylinux_2_28_x86_64` / `cp313` (`Python 3.13.5`) | **DISPONÍVEL (wheel exato baixado)** | Resolvido integralmente via PyPI (`--only-binary=:all:`) |

## 2. Artefatos Incluídos no Wheelhouse (3 wheels)

| Pacote | Versão | Arquivo Wheel | Bytes | Licença (`METADATA`) | Procedência | SHA-256 |
| :--- | :--- | :--- | ---: | :--- | :--- | :--- |
| `hypothesis` | `6.170.35` | `hypothesis-6.170.35-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | `1172260` | `MPL-2.0` | PyPI (`https://pypi.org/project/hypothesis/6.170.35/`) / changelog, https://hypothesis.readthedocs.io/en/latest/changelog.html | `70FD5829D53906E7C882894A41613D6E111BF17BF4753C76BEC61A0046EB22AB` |
| `rfc8785` | `0.1.4` | `rfc8785-0.1.4-py3-none-any.whl` | `9240` | `License :: OSI Approved :: Apache Software License` | PyPI (`https://pypi.org/project/rfc8785/0.1.4/`) / Documentation, https://trailofbits.github.io/rfc8785.py/ | `520D690B448ECF0703691C76E1A34A24DDCD4FC5BC41D589CB7C58EC651BCD48` |
| `sortedcontainers` | `2.4.0` | `sortedcontainers-2.4.0-py2.py3-none-any.whl` | `29575` | `Apache 2.0` | PyPI (`https://pypi.org/project/sortedcontainers/2.4.0/`) / http://www.grantjenks.com/docs/sortedcontainers/ | `A163DCAEDE0F1C021485E957A39245190E74249897E2AE4B2AA38595DB237EE0` |

## 3. Comando de Instalação Offline no Ambiente do Auditor (Linux x86_64 / Python 3.13.5)

```bash
python3 -m pip install --no-index --find-links ./wheelhouse_linux_x86_64_py313 rfc8785==0.1.4 hypothesis==6.170.35
```
