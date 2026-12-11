# THOTH.ai — Reprodução Antes e Depois (`DEV8-B03-R`: `0.7.0.dev8` → `0.7.0.dev9`)

**Log bruto ANTES (sobre `0.7.0.dev8` não modificado):** `regression_logs/M2B_DEV8_BEFORE_DEV8_B03_R_REPRODUCTION.log` (SHA-256: `650F3EB84EA2DCF5FB766FA314E8280EE0BCA25127A4AC920CC0A4A1A8D0BBF8`)  
**Logs brutos DEPOIS (sobre `0.7.0.dev9`):**
- Windows CPU sem PyTorch: `regression_logs/M2B_DEV9_NO_TORCH_WINDOWS_PY315.log`
- Linux Alpine CPU sem PyTorch: `regression_logs/M2B_DEV9_LINUX_NO_TORCH.log`
- Linux Ubuntu 24.04.5 CPU acumulado `[neural]`: `regression_logs/M2B_DEV9_FULL_CPU_LINUX_PY312.log`
- Linux Wheel fora do checkout: `regression_logs/M2B_DEV9_LINUX_WHEEL_OUTSIDE_CHECKOUT_NO_TORCH.log`

---

## 1. Matriz Comparativa `IDX-01`..`IDX-15` + Controle E2E

| Controle | Caso de Teste | Resultado ANTES (`0.7.0.dev8`) | Resultado DEPOIS (`0.7.0.dev9`) |
| :--- | :--- | :--- | :--- |
| `IDX-01` | Omissão total (`{}`) e parcial de claim em `claims_by_prop` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-02` | Duplicação de claim em `claims_by_prop` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-03` | Omissão total (`{}`) e parcial de evidência em `evidences_by_claim` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-04` | Duplicação de evidência em `evidences_by_claim` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-05` | Omissão de undercutter em `undercutters_by_evidence` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-06` | Duplicação de undercutter em `undercutters_by_evidence` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-07` | Omissão de undercutter em `undercutters_by_justification` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-08` | Duplicação de undercutter em `undercutters_by_justification` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-09` | Omissão de justificativa em `justifications_by_target_prop` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-10` | Duplicação de justificativa em `justifications_by_target_prop` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-11` | Chave vazia espúria, entidade incompatível, ordem invertida, objeto clonado | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (`THOTH-ERR-INTEGRITY-500:CORRUPT_SNAPSHOT_INDEX`) |
| `IDX-12` | Construção direta `CognitiveGraphSnapshot(...)` e `dataclasses.replace(...)` | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (ambos bloqueados; construção direta válida preservada) |
| `IDX-13` | Permutação aleatória (15×) dos registros de entrada com igualdade canônica | **PASSED** (controle positivo) | **PASSED** (igualdade canônica e JCS SHA-256 preservados) |
| `IDX-14` | Consulta contraditória legítima preservando `FDE B`, conflito e proveniência | **PASSED** (controle positivo) | **PASSED** (`ABSTAINED_UNRESOLVED_CONFLICT`, `e_aff`/`e_neg` e `c_aff`/`c_neg`) |
| `IDX-15` | Paridade JCS SHA-256 entre `build()`, construtor direto e loader SQLite RO | **PASSED** (controle positivo) | **PASSED** (3 caminhos com digest RFC 8785 JCS idêntico) |
| `E2E-HIDE` | Tentativa de ocultar evidência/claim contraditório via índice secundário | **FAILED** (`DID NOT RAISE ThothError`) | **PASSED** (bloqueado antes de qualquer consulta ou atestação) |

---

## 2. Síntese Objetiva

- **ANTES (`0.7.0.dev8` não modificado):** `13 failed, 3 passed` — todas as 13 sondas negativas (`IDX-01`..`IDX-12` + `E2E-HIDE`) falharam exatamente por `DID NOT RAISE ThothError`, comprovando a reprodução objetiva de `DEV8-B03-R`.
- **DEPOIS (`0.7.0.dev9`):** **`16 passed, 0 failed`** em todos os 4 ambientes auditados (incluindo sonda explícita no wheel instalado fora do checkout em Linux sem PyTorch).
