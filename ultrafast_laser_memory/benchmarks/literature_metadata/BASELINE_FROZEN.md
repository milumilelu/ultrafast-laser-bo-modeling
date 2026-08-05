# Frozen Baseline（2026-08-05）

- git commit: `0973501`（feat(benchmark): complete corpus annotation - gold 203 papers）
- gold SHA256: `7ACC67C5C2BDD8D1B01F6811F4F94146257A71FD0945EEDCA7E2E94D556EEFEF`
- 文件: `gold/annotations.jsonl`（203 篇，schema 0 errors）
- 冻结范围: gold 定义在 ontology-v2（Germanium / HexagonalBoronNitride / welding）
  评估与消融之前保持不可变；新 canonical 只作为 ablation 分支讨论。
- 基线用途: v1 LLM 指标（30 篇 pilot → 203 篇全量）必须与此 SHA 对齐。
