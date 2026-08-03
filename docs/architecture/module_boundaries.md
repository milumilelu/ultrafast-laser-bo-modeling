# Module Boundaries（Architecture Boundary Refactor v1）

> 目标不是"目录漂亮"，而是**依赖方向稳定**。以下边界是 CI 强制项
> （`.importlinter` + GitHub Actions），新增代码违反即失败。

## 依赖方向总图（目标状态）

```text
                ultrafast_app            （Composition Root，可依赖一切）
                     │
      ┌──────────────┼───────────────┐
      ▼              ▼               ▼
 ultrafast_agent  ultrafast_e2p  ultrafast_bo
      │              │               │
      ├────→ ultrafast_knowledge     │
      ├────→ ultrafast_memory        │
      │                              │
      └──────────────┬───────────────┘
                     ▼
              ultrafast_domain
                     ▲
                     │
           ultrafast_integrations
```

## 各包边界

### ultrafast_app（PR-02 新建）

- Owns：API 装配（routers/dependencies）、CLI 装配、bootstrap、lifecycle、demo、doctor、reports 出口
- Does not own：任何业务 Service 的实现；Router 只调 Service，不得内联 SQL/embedding/rerank
- Allowed dependencies：一切项目包
- Forbidden dependencies：无（它是 Composition Root）
- 其他任何包 **不得 import ultrafast_app**

### ultrafast_agent

- Owns：Agent 编排（runtime/chat/tools/skills/jobs/proposals）、可观测性
- Does not own：RAG 检索、E2P 计算、BO 算法、数据库、FastAPI
- Allowed dependencies：ultrafast_bo、ultrafast_domain、ultrafast_integrations（目标态还有 ultrafast_knowledge、ultrafast_memory、ultrafast_e2p）
- Forbidden（CI）：ultrafast_app、ultrafast_e2p、ultrafast_knowledge、ultrafast_memory
- 原则：Agent 是 orchestration consumer，不是基础设施；换掉 Agent 时 RAG/E2P/BO/Memory 仍可独立工作

### ultrafast_e2p

- Owns：EvidenceClaim、ApplicabilityReport、PriorSpec、ModelPolicy、PriorConflict、E2PRun
- Does not own：RAG 检索、LLM chat、数据库连接、BO 优化器、设备配置、EvidencePack（属于 Knowledge）
- Allowed dependencies：无（纯科学层，仅标准库 + numpy）
- Forbidden（CI）：所有其他项目包
- 输入必须是 `TaskScope + EvidenceBundle + DataProfile`，不得出现 `db_session / rag_client / llm_client`

### ultrafast_bo

- Owns：BO 科学核心（surrogate/搜索空间/acquisition/lifecycle/governance）
- Does not own：Agent 编排、RAG、E2P 的 Evidence 收集（可用 E2P 的 PriorSpec 作为输入）
- Allowed dependencies：ultrafast_e2p、ultrafast_domain
- Forbidden（CI）：ultrafast_agent、ultrafast_knowledge、ultrafast_memory、ultrafast_app

### ultrafast_knowledge（PR-04 新建）

- Owns：literature 入库/去重、RAG 检索（retrieval/index/fusion/reranker/metadata_filter）、知识治理（candidates/review/use_gate/bootstrap）、EvidencePack
- Does not own：EvidenceClaim/PriorSpec（属于 E2P）、PDF/OCR/embedding/vector store（属于 integrations）
- Allowed dependencies：ultrafast_domain、ultrafast_integrations、ultrafast_shared
- Forbidden（目标）：ultrafast_agent、ultrafast_app
- 边界：`Knowledge → EvidencePack ──boundary── E2P → EvidenceClaim/PriorSpec`

### ultrafast_memory（PR-06 瘦身后）

- Owns：Session Memory、WorkingContext、Process Experience Memory、Memory Retrieval
- Does not own：equipment/trial/process_workflow/reports/demo/doctor/rag/llm（迁出中）
- 判断标准：**删除这条信息后，系统只是"忘记过去"，还是某项业务能力消失？** 前者属于 Memory
- Allowed dependencies（目标）：ultrafast_domain、ultrafast_integrations、ultrafast_shared
- Forbidden（目标）：ultrafast_agent、ultrafast_knowledge、ultrafast_bo、ultrafast_e2p、ultrafast_app

### ultrafast_domain

- Owns：领域模型与领域包（task/trial/evidence/knowledge/review/equipment/process + domain packs）
- Forbidden（CI）：一切其他项目包（叶子）

### ultrafast_integrations

- Owns：SQLite/SQLAlchemy 持久化、LLM adapter、embedding、OCR、CAM、向量存储客户端
- Does not own：业务逻辑；通过 Port（Protocol）被 domain/knowledge 调用
- Forbidden（目标）：ultrafast_agent、ultrafast_knowledge、ultrafast_memory（适配器不依赖业务包）
- 当前例外（migration_pending）：`ultrafast_integrations.storage.* → ultrafast_memory.db.*`（PR-07 消除）

### ultrafast_shared

- Owns：config、errors、ontology、logging 等极少量技术公共设施
- Forbidden（CI）：一切其他项目包（叶子）

## 当前 CI 强制（enforced）契约

见 `.importlinter`：

1. `domain-leaf`：Domain 不得依赖任何项目包
2. `e2p-leaf`：E2P 不得依赖任何项目包
3. `shared-leaf`：Shared 不得依赖任何项目包
4. `bo-not-on-orchestration`：BO 不得依赖 Agent/Memory/Knowledge/App
5. `agent-not-on-infra-core`：Agent 不得依赖 Memory/E2P/App/Knowledge（含一条已知迁移边豁免）

迁移目标契约（memory-not-on-e2p / memory-not-on-agent / knowledge-not-on-agent-app /
integrations-not-on-apps）已在 `.importlinter` 中以注释形式登记，逐 PR 解锁。
