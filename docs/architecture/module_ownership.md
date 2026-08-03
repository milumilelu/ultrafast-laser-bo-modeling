# Module Ownership Matrix（Architecture Boundary Refactor v1）

> 每个模块标注归属状态：`canonical`（唯一真实现）/ `legacy`（应删除）/
> `compatibility`（转发垫片，保留至验收冻结后一个版本）/ `migration_pending`（待迁移）。
> 新增功能一律进入 canonical 模块；不得再向 legacy/compatibility 添加逻辑。

## 包级

| Package | 状态 | 说明 |
|---|---|---|
| `ultrafast_agent` | canonical | Agent 编排平台（runtime/tools/skills/jobs） |
| `ultrafast_bo` | canonical | BO 科学核心 |
| `ultrafast_domain` | canonical | 领域模型与领域包 |
| `ultrafast_e2p` | canonical | E2P 科学层（PR-01 前一轮建立） |
| `ultrafast_integrations` | canonical | 基础设施适配器（storage/ocr/cam/vision） |
| `ultrafast_memory` | migration_pending | 正在按 Strangler 迁移瘦身；仅 session/working_context/process_experience 留在最终态 |
| `ultrafast_shared` | canonical | 技术公共设施（config/errors/ontology） |
| `ultrafast_app` | 待建（PR-02） | Composition Root：API/CLI/bootstrap/demo/doctor |
| `ultrafast_knowledge` | 待建（PR-04） | literature/RAG/知识治理/EvidencePack |

## 模块级（`ultrafast_memory` 内部迁移清单）

| 当前路径 | 状态 | 最终归属 | 处理 |
|---|---|---|---|
| `app/` | migration_pending | `ultrafast_app/` | PR-02 整体迁，旧路径留 shim |
| `apps/api/` | migration_pending | `ultrafast_app/api/` | PR-02 迁，shim |
| `demo/` | migration_pending | `ultrafast_app/demo/` | PR-02 迁 |
| `doctor/` | migration_pending | `ultrafast_app/doctor/` | PR-02 迁 |
| `agent_runtime/` | migration_pending | `ultrafast_agent/runtime/` | PR-03 迁 |
| `chat/` | migration_pending | `ultrafast_agent/chat/` | PR-03 迁 |
| `rag/` | migration_pending | `ultrafast_knowledge/rag/`（retrieval） | PR-04 迁，**不改算法** |
| `literature/` | migration_pending | `ultrafast_knowledge/literature/` | PR-04 迁 |
| `knowledge/` | migration_pending | `ultrafast_knowledge/governance/` | PR-04 收敛 |
| `knowledge_bootstrap/` | migration_pending | `ultrafast_knowledge/governance/bootstrap/` | PR-04 迁 |
| `knowledge_review/` | migration_pending | `ultrafast_knowledge/governance/review/` | PR-04 迁 |
| `knowledge_use/` | migration_pending | `ultrafast_knowledge/governance/use_gate/` | PR-04 迁 |
| `equipment/` | migration_pending | domain 模型 + app/application 服务 | PR-06 迁出 |
| `trial/` | migration_pending | domain/application | PR-06 迁出 |
| `process_workflow/` | migration_pending | agent/application | PR-06 迁出 |
| `process_recommendations/` | compatibility | `ultrafast_agent.process_recommendations`（已是 shim） | 保留 |
| `documents/` | compatibility | `ultrafast_agent.documents`（已是 shim） | 保留 |
| `process_memory/` | canonical | `ultrafast_memory/`（最终态） | 保留 |
| `reports/` | migration_pending | `ultrafast_app/` 或独立 reporting | PR-06 迁出 |
| `validation/` | migration_pending | domain/application | PR-06 迁出 |
| `parsers/` | migration_pending | `ultrafast_integrations/` | PR-06 迁出 |
| `normalization/` | migration_pending | domain 或 knowledge | 按业务语义判定 |
| `ingestion/` | migration_pending | knowledge / integrations | 按业务/技术区分 |
| `llm/` | migration_pending | `ultrafast_integrations/llm/` | PR-07 前可先行 |
| `db/` | migration_pending | `ultrafast_integrations/persistence/` | **最后迁（PR-07）** |
| `migrations/` | migration_pending | `ultrafast_integrations/persistence/migrations/` | **最后迁（PR-07）** |
| `schemas/` | legacy | domain/API DTO | 消除重复 |

## 其他已知重复（不阻塞重构，登记备查）

| 位置 | 处理 |
|---|---|
| 根 `packages/process_optimization\|modeling` vs `ultrafast_bo` | 两套 BO 核心；Topic2 侧为验收冻结边界，语义已对齐（soft prior）；收敛方案另行决策 |
| 根 `packages/e2p` | 已收敛为 `ultrafast_e2p` 的契约适配层（canonical） |

## 规则

1. 新增代码只能写进 canonical 或 migration_pending 模块的"目标包"；
2. legacy/compatibility 路径只允许 shim 转发，禁止新增逻辑；
3. 迁移只搬 ownership，不改算法行为（结构重构与算法重构分离）；
4. 每搬一个模块，同步更新本矩阵与 `.importlinter`（必要时解锁目标契约）。
