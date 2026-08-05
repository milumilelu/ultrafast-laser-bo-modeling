# Topic2 架构收敛审查 — Current System Truth

日期：2026-08-05 ｜ 方式：全库只读审计（根目录 + `ultrafast_laser_memory` + `apps/topic2_frontend`），所有结论均基于实际代码，附证据位置。这是 P0-B「功能—数据—代码—验收全链路收敛」的第一阶段产物（审计冻结，未改业务代码）。

---

## 1. 系统全景：三个运行时、两层契约

| 运行时 | 代码位置 | 端口 | 身份 |
|---|---|---|---|
| Topic2 后端（确定性） | `apps/topic2_backend`（薄壳）→ `packages/*`（领域） | 8010 | 托管 UI + 23 个 `/api/v1` 端点 + `/agent-api` 代理 |
| Agent 服务 | `ultrafast_laser_memory/src/ultrafast_app` 等 10 个 `ultrafast_*` 模块 | 8011 | 84 个端点：chat/equipment/literature/rag/knowledge/trial/bo/e2p/reports/jobs/scientific |
| 前端 | `apps/topic2_frontend`（React18+Vite5+Zustand4+Router7） | Vite dev | 7 页；Topic2 业务走 `/api/v1`，Agent 面板走 `/agent-api`（同源代理） |

**关键事实**：Topic2 后端自身不 import 任何 `ultrafast_*`，但 `packages/e2p/__init__.py` 与 `packages/process_modeling/__init__.py` 通过 `sys.path.insert` 注入 `ultrafast_laser_memory/src` 并 `from ultrafast_e2p import ...`。即：**「Topic2 不依赖 Agent」成立，但「Topic2 依赖 Agent 仓库里的科学核心 ultrafast_e2p」**——运行时依赖真实存在，只是以 sys.path hack 形式。反向（agent→topic2）：`apps/topic3_agent/topic2_integration.py` 经 `packages.topic2_client.Topic2Client`（默认 8002，见 §7-B2）。

---

## 2. 功能真值表（Function | UI | API | App Service | Domain/Core | DB | Tests | Agent Tool | 决策）

符号：✓ 完整 / ~ 部分 / ✗ 无 ｜ 主链 = 是否在唯一确定性业务链上 ｜ Agent 工具 = 是否经 Agent 触达

| 功能 | UI | API | Application Service | Domain/Core | DB | Tests | Agent Tool | 主链 | 决策 |
|---|---|---|---|---|---|---|---|---|---|
| TaskContext / TaskScope | ✓ TaskPage | ✓ `/e2p/prepare` 等 | ✓ `Topic2Service` | ✓ 两处 TaskScope 副本* | ✓ | ✓ | 读（上下文注入） | ✓ | **KEEP**（清冗余副本） |
| Equipment Profile / machine bounds | ✓ EquipmentManager | ✓ `/equipment/*` + `/optimization/recommend` | ✓ equipment/service + bounds.py | ✓ domain/equipment | ✓ equipment_profile 等 5 表 | ✓ | get_equipment_context | ✓ | **KEEP** |
| Literature ingestion（PDF 链） | ✗ | ✓ `/literature/*` | ✓ literature/service.py | ~ 4 类解析器 | ✓ 8 表 | ~ | ingest_files | ✓ | **KEEP + REFACTOR（P0-A）** |
| Metadata enrichment | ✗ | ✗（无独立端点） | ~ regex 直填 | ~ `raw_pdf_loader.py:117-153` | ✓ paper.material:str | 不足 | 无 | ✓ | **REFACTOR（P0-A 主靶）** |
| RAG | ✓ 证据面板 | ✓ `/rag/*` + `/e2p/evidence-candidates` | ✓ query_service | ✓ hybrid/vector/lexical/RRF/rerank | ✓ 8 表 | Gold | search_knowledge | ✓ | **KEEP** |
| Scientific Analysis（Map→Reduce→Critic） | ✓ 进度面板 | ✓ `/api/v1/scientific-analysis/*` | ✓ ScientificAnalysisService + JobService | ✓ source_mapper/synthesizer/critic | ✓ source_scientific_analysis 缓存 | ✓ | 无（页面直调） | ✓ | **KEEP** |
| Knowledge Governance（use-gate/review） | ~（Agent 面板内） | ✓ `/knowledge/*` | ✓ KnowledgeUseApplicationService | ✓ review/gate + policy | ✓ 5 表 | ✓ | review_knowledge_item | ✓ | **KEEP** |
| E2P | ✓ ModelingPage | ✓ `/e2p/*` | ✓ 适配层 packages/e2p | ✓ **ultrafast_e2p（leaf，唯一算法体）** | ✓ evidence/runs | ✓ 密集 | 无 | ✓ | **KEEP（修适配层机制，§7-A1）** |
| Physics Feature Engine | ✓ 辨识页 | ✓ identification-v2 | ✓ | ✓ 11 公式 + engine | ✓ | ✓ | 无 | ✓ | **KEEP** |
| Parameter Identification | ✓ V2 三模式 | ✓ `/api/v1/scientific/identification-v2` | ✓ identify_v2 | ✓ identification/ | ✓ runs | ✓ | 无 | ✓ | **KEEP**（V1 已删） |
| Modeling / 模型比较 | ✓ ModelingPage | ✓ `/models/train`+`/evaluate` | ✓ train_model | ✓ model_selection/registry | ✓ models 表 | ✓ | 无 | ✓ | **KEEP** |
| BO / Optimization | ✓ OptimizationPage | ✓ `/optimization/recommend` | ✓ recommend（topic2）/ ultrafast_bo（agent） | **两套 BO 引擎*** | ✓ 双轨* | ✓ 双轨 | recommend_process_parameters | ✓ | **MERGE（§7-A3）** |
| Process DB / 实验库 | ✓ DatabasePage | ✓ `/experiments*` | ✓ repository | ✓ | ✓ 9 表 | ✓ | retrieve_process_memory | ✓ | **KEEP** |
| Observation / 反馈闭环 | ~ | ✓ `/process-recommendations/{id}/feedback` | ✓ BOEligibilityService | ✓ process_workflow/closure | ✓ 双轨* | ✓ | record_process_result | ✓ | **MERGE（§7-A3）** |
| Jobs / run / trace / 版本 | ✓ RunsPage | ✓ `/runs*`、`/jobs/*` | ✓ trace/job service | ✓ | ✓ 双轨 run trace* | ✓ | 无 | ✓ | **KEEP（统一 run 溯源，§7-A4）** |
| `/chat` Agent（含 MainAgentLoop） | ✓ AgentSidebar（非流式） | ✓ `/chat/*` | ✓ chat/service + main_agent_loop | ✓ planner/actions/working_context | ✓ 5 表 | ~ | — | 旁路 | **KEEP（降为旁路，§4 链5）** |
| manage_trial / manage_process | 经 Agent 面板 | ✓ `/tasks/{id}/trial/*`（Agent 服务） | ✓ TrialApplicationService + ProcessWorkflowRepository | ✓ domain/trial/policy | ✓ 0002/0006/0012 表 | ✓ | manage_trial、manage_process | **重构目标** | **REFACTOR（§7-A2）** |
| Skill Router / RoutePlan | ~ | ✓ `/chat/...` | ✓ hybrid_router | ✓ rule/manual/debug | ✓ chat_route_trace | ~ | 提示层 | 旁路 | **KEEP（hint-only，已是简化态）** |
| thinking_status / progress | ✓ | ✓ `/thinking-status` | ✓ EventStateProjector | ✓ events | ✓ | ~ | — | 旁路 | **KEEP（UX，不深化）** |
| 历史 `skill_router.py`（chat/） | ✗ | ✗ | ~ 兼容残留 | ✓ | ✗ | ~ | 路由回退 | 旁路 | **DEPRECATE（§7-C3）** |
| `agent_skills/` 9 项 SKILL.md | — | — | — | 文档型 | — | — | 零代码引用 | 旁路 | **DEPRECATE 或移入 docs（§7-C3）** |
| PowerShell TUI | — | — | — | **无代码**（仅 TUIRenderer 渲染器） | — | — | — | — | **DEPRECATE（文档纠正，§7-C1）** |
| MockWebSearch / OpenAIWebSearch stub | — | ✓ `/knowledge/bootstrap-web` | ✓ governance_bootstrap | ✓ MockWebSearchClient | ✓ | ~ | bootstrap_external_knowledge | 旁路 | **DEMO_ONLY（显式标注）** |
| TGV Demo（CRL 专用） | — | ✓ `/demo/tgv/run` | ✓ DemoService | ✓ domain_packs/crl | ✓ demo_fixture | ✓ | 无 | — | **DEMO_ONLY（隔离已成立）** |
| experience_extractor / rule_promotion（自动规则） | — | — | **NotImplementedError stub** | ✗ | ✗ | ✗ | ✗ | — | **删除 stub（红线：禁止自动 validated rule）** |
| CAM 导出 | — | ✓ `/process-recommendations/{id}/cam-parameters` | ✓ ProcessRecommendationService | ✓ integrations/cam + domain_packs | ✓ 0009 表 | ✓ | 无 | Topic3 接口 | **KEEP（边界：只导出校验，不控制机床）** |
| 真实机床控制 / 商业 CAD-CAM | — | — | — | — | — | — | — | — | **不做（正确边界，维持）** |

`*` 标注项见 §7-A 跨系统重复清单。主链判定依据 §4 业务链图。

---

## 3. 唯一确定性主链（冻结定义）

```
TaskContext
   ├─ 实验数据（import/编辑 → dataset 版本化）
   └─ 知识：Literature Ingestion → Metadata Enrichment → RAG
              → Scientific Analysis（Source Map 缓存 → Reduce → Critic）
              → Governance（use-gate / review）
              → E2P（EvidenceBundle → ModelPolicy → PriorSpec → ConstraintSpec）
                      ↓
          Physics Features（缺输入→unavailable，不静默假设）
                      ↓
          Parameter Identification → Modeling（Group-CV 无泄漏）→ Optimization（GP-UCB + soft prior）
                      ↓
          Recommendation → Observation（反馈）→ 数据回库
```

Agent 定位（旁路，不进必经链）：`MainAgentLoop` → 同一批 application service（8 前台工具全部是服务包装），仅 `recommend_process_parameters` 编排、`manage_trial/manage_process` 状态推进有 Agent 侧逻辑（见 §7-A2）。

**数据合同链**（已验证存在性，标注缺口）：
`TaskContext` → `EvidenceCorpusPack`（ultrafast_knowledge/corpus/schemas）→ `ScientificKnowledgePack`（scientific/schemas）→ `GovernedPriorArtifact`（e2p/application/prior_artifact，BO 消费 prior 唯一容器 ✓）→ `E2P`（FeatureSpec/PriorSpec/ModelPolicySpec/ConstraintSpec，e2p/domain/specs.py）→ `DataProfile` → IdentificationResult（**~ 部分 dict，未冻结**）→ ModelRun（**双轨：topic2 models 表 vs agent BOModelRegistry**）→ OptimizationRun（**双轨：topic2 runs vs agent bo_run_trace**）→ Recommendation（**双轨：topic2 recommendations vs agent process_recommendation**）→ Observation（**双轨：feedback vs trial_observation_v2**）。

---

## 4. 按业务链审查（输入/转换/落库/失败/unknown）

### 链1：PDF → ingestion → metadata → paper → chunk → RAG → EvidenceCorpusPack
- 输入：目录扫描（`/literature/inventory` → `/literature/ingest`，mode=auto，force）｜ PyMuPDF 解析、OCR 走 background job（paddleocr handler）
- metadata：**regex 直填**（`raw_pdf_loader.py:117-153`：材料正则表、`material_grade="T300"` 硬编码、激光 fs/ps 正则、工艺正则）；structured_loader 走 JSONL/CSV 卡片字段
- 落库：`literature_paper`（material/process_type/laser_type 均为 str）、section、chunk（450 token、section_type）
- 失败：quality 报告 + 低文本量→needs_ocr；dedup 按 sha256/DOI/title_year
- canonicalization：材料/工艺/激光 → Canonical ID 发生在 **RAG metadata_filter（evidence_waterfall）与 relaxed_query**，而非入库时
- **unknown 处理：无显式 unknown 语义**。regex 未命中→空串→paper 无标签→RAG 侧按"无标签"进入 relaxed 放宽，但不是结构化的 `known_match/unknown/known_mismatch` 三分；`relaxed_query.py` 的"材料过滤分级放宽"是当前唯一兜底
- 测试：仅 chunk/去重/解析器级，**无 metadata 标注 benchmark、无 abstention 度量**（P0-A 直接依据）
- 结论：**主链骨架完整，中间层（语义角色判定、canonical ID 入库、unknown 协议、证据页号）缺失**

### 链2：EvidenceCorpusPack → ScientificAnalysis → Validation → Governance → E2P
- 完整：`scientific-retrieval/build-corpus`（多意图规划）→ `analyze`（Map：每 Source 单次 LLM、并发 3~4，落 `source_scientific_analysis` 缓存表；→ Validate（确定性五查）→ Coverage → Reduce → Selective Critic）→ `/validate` 确定性校验 → KnowledgeUseGate → approved-only → E2P
- 无 Key：503 + 配置指引，**无 mock 降级**（`scientific_pipeline.py build_llm_client` 唯一 503 点）✓ 红线符合
- 缺口：job 进度轮询是前端 2s 轮询，非事件流（可接受）；coverage 未达 100% 时的降级路径未见显式 unknown 标记

### 链3：Dataset → Physics Feature → Identification → Modeling → BO
- 完整。`build_data_profile` → `identify_v2`（raw/physics/hybrid 三模式，E2P 驱动特征列表）→ `select_model`（Group-CV 防泄漏）→ `recommend_with_soft_prior`（GPR + UCB + E2P 软先验，机器边界唯一硬约束）✓
- 注意：链3 的 BO 是 **topic2 版 process_optimization**；agent 侧另有 **ultrafast_bo**（同样 GPR+UCB+soft prior，另带 cold-start/hybrid/data-driven 分段与 BOModelRegistry）。两套引擎、两套 run trace、两套模型注册表（§7-A3/A4）

### 链4：Recommendation → Experiment → Observation → Database
- topic2 侧：recommendations 表 → 用户执行 → feedback（`/process-recommendations/{id}/feedback`，BOEligibilityService 8 条资格规则 → bo_training_sample_candidate → 显式批准才进训练集）✓ 无自动晋升
- agent 侧：record_process_result → ProcessLearningService.record（事实先记、候选后建）✓；manage_trial 结果 → evaluate → formal_process_unlocked → manage_process
- **两套 Observation/推荐存储并存**，Topic3 对接时须先统一（§7-A3）

### 链5：Agent → Application Services
- 8 前台工具（v33）+3 按需，均包装确定性服务；`FOREGROUND_SAFE_TOOL_NAMES` 在 `tool_registry.py:37`，`capability_discovery` 无条件暴露、与 Skill 解耦 ✓
- **例外（§7-A2）**：manage_trial/manage_process 的"候选只能来自 observation 窗口"守卫（`_approved_trial_candidates_from_observations` / `_approved_formal_window_from_observations`）与 recommend_process_parameters 的策略编排在 tool_registry 内，属 Agent 侧业务状态，未下沉到确定性服务
- route_plan：每消息生成、hint-only（`router_is_hint_only: True`），不 gate 工具 ✓；session_state 7 个 agent 键持久化于 chat_session_state —— 与科学任务状态（runs/trial/process 表）**分库分域**，目前无跨域状态分裂的直接证据，但双轨 run trace（A4）是分裂温床

---

## 5. 架构红线验证（对照 AGENTS.md，全部实测通过）

| 红线 | 证据 |
|---|---|
| GovernedPriorArtifact 是 BO 消费 prior 唯一容器 | prior_compiler/prior_artifact 结构封堵；`_BOCoreEngine` 无裸 PriorSpec 路径；`test_search_space_soft_prior` 等 |
| E2P leaf 契约 | e2p import 面仅 numpy/pandas/scipy/sklearn/pydantic/stdlib；import-linter `e2p-leaf` 契约在 `test_architecture_boundaries.py` 运行 |
| 设备边界唯一硬约束；prior 只改排序 | SearchSpaceBuilder 注释 + conflict multiplier + `test_machine_bounds_are_never_violated` |
| approval ≠ strength | prior_compiler 逐条校验，默认 medium |
| LLM 科学精读无 mock 降级 | 唯一 503 点（`scientific_pipeline.py`）+ hint 文案 |
| Source Map 缓存 | `source_scientific_analysis` 表 + `SQLiteSourceAnalysisCache` |
| 物理特征缺输入 → unavailable 带原因 | engine.provenance + spot_radius 缺失整链 unavailable |

---

## 6. 测试盘点

- 根 `tests/`：26 文件（acceptance 14、unit 4、contract 1、integration 1 + 其他），覆盖 E2P DoD、软先验、Group-CV、机器边界、后端独立启动（`test_topic2_backend_starts_without_agent`）
- `ultrafast_laser_memory/tests/`：26 文件，覆盖红线契约、科学管线、RAG gold schema、辨识 V2、BO 治理
- 前端：7 文件（vitest），覆盖 store/api/lib/组件渲染
- benchmarks：`rag_gold_benchmark.jsonl`（10 条种子，gold_chunk_ids 为空，仅 scope 级）、`prior_ablation`（含结论：correct prior 当前未提升 sample efficiency；wrong prior 经 decay 可控）
- **缺口**：无文献 metadata 抽取 benchmark（P0-A 要建）；前端无 E2E；identification/optimization 的 Agent 侧端点无独立验收

---

## 7. 问题清单（按严重度）

### A 级 — 架构歧义（P0-B 主靶）

1. **A1「双 E2P」适配机制是 sys.path hack**：`packages/e2p/__init__.py`、`packages/process_modeling/__init__.py` 注入 `ultrafast_laser_memory/src` 路径。算法体唯一（ultrafast_e2p）不算重复，但 topic2 无法脱离 memory 仓库独立部署，"确定性后端独立"声明需修正措辞；建议改为正式可编辑安装（仅安装 e2p 分发）消除 hack。
2. **A2 试切/正式加工编排仍部分在 Agent 内**：README 声称 Main Agent 编排；现状是 domain 状态机（`ultrafast_domain/trial/policy.py`、`process_workflow/closure.py`）在服务层（TrialApplicationService/ProcessWorkflowRepository）之上，但 `manage_trial/manage_process` 的候选窗口守卫与 `recommend_process_parameters` 的策略编排逻辑内嵌 `tool_registry.py`。**重构方向**：守卫下沉到确定性 Application Service（TrialApplicationService 内建 allowed_candidates 校验、RecommendationService 内建 source_strategy），Agent 工具退化为纯包装，杜绝「UI/Agent/Backend 三套状态」。
3. **A3 双 BO/双推荐/双观察存储**：topic2 `process_optimization.recommend_with_soft_prior` vs agent `ultrafast_bo`（含 cold-start 分段、BOModelRegistry、bo_run_trace）；recommendations 表 vs process_recommendation 表；feedback vs trial_observation_v2。**MERGE 决策**：Topic3 对接前须确定唯一「正式推荐」存储与唯一模型注册表（建议：topic2 侧为验收主链，agent 侧保留为 Agent 包装层，统一经 `packages.topic2_client` 与 `/process-recommendations/*` 数据合同）。
4. **A4 双 run trace**：topic2 `runs` 表 vs agent `recommendation_run_trace`/`agent_trace_event`。验收复现须先定义「一篇 run 的可追溯集合」归属（建议保留两域 trace 但冻结跨域 id 引用契约：agent trace → task_id/run_id 关联）。

### B 级 — 配置/契约漂移

1. **B1 端口不一致**：`packages/topic2_client/client.py:18` 默认 8002、`apps/topic2_frontend/vite.config.ts` 代理 8002/8000，与 AGENTS.md 8010/8011 约定不符（dev 下 Topic3 集成会打错端口）。统一为 8010/8011。
2. **B2 前端死适配器**：`api/topic2.ts`（statistics/getParameterIdentification/getModel/getOptimization）与 `api/agent.ts`（buildCorpus/analyzeCorpus/validateKnowledge）已定义但无页面调用；Layout 与 AgentSidebar 双健康探测。
3. **B3 冗余定义**：TaskScope/DataProfile 在 `e2p/domain/evidence.py` 与 `e2p/domain/task_scope.py` 双份（后者为导出源）；topic2 `EvidenceBundle`（packages/e2p/domain）与 ultrafast_e2p 的 Bundle 形状重复；`packages/process_modeling/model_registry.py`、`model_selection.py` 标注 deprecated 仍存在。

### C 级 — 文档-代码冲突（审计直接产出）

1. **C1 TUI**：`implementation_status_matrix.md`、`docs/architecture/current_state.md`、`target_state.md` 声称 PowerShell TUI implemented；实际 `ultrafast_app/main.py:10` `COMMANDS={"api","doctor","demo"}`，无 TUI 代码（TUIRenderer 仅是事件渲染器）。**决策：文档改判 DEPRECATE（无实现）**。
2. **C2 工具清单**：`ultrafast_laser_memory/docs/tools/tool_inventory_after.md` 声称 6 个前台工具，代码 v33 为 **8 个**（漏 `retrieve_process_memory`、`review_knowledge_item`）。
3. **C3 陈旧引用**：`scripts/demo_replay.ps1`、`docs/governed_runtime_bo_cam_migration.md` 引用 `python -m ultrafast_memory.app.main/cli`（源已删除，仅剩 .pyc）；`implementation_status_matrix.md` 称 11 个 router，实际 `api/routers/__init__.py:18` 注册 **14 个**。
4. **C4 agent_skills/ 9 项 SKILL.md 零代码引用**（grep 全仓零命中），与运行时 6 项 contracts.yaml 并存——属历史 skill 体系残留，`docs/skills/skill_inventory.md` 已有处置矩阵（merge/deprecate）。建议按矩阵执行删除或归档，并删除 `ultrafast_knowledge/governance_knowledge/experience_extractor.py`、`rule_promotion.py` 两个 NotImplementedError stub（红线一致：禁止自动 validated rule）。

---

## 8. 决策汇总（KEEP / REFACTOR / MERGE / DEPRECATE / DEMO_ONLY）

**KEEP（主链核心，不动）**：TaskContext、Equipment/Bounds、RAG、Scientific Analysis、Governance、E2P 算法体、Physics Engine、Identification V2、Modeling、Process DB、Jobs/run trace、CAM 导出校验边界、真实机床控制=不做。

**REFACTOR（第二阶段起）**：
- **P0-A 靶**：Literature Metadata Enrichment V2（§9）
- **A1**：packages/e2p、process_modeling 的 sys.path 注入 → 正式安装契约
- **A2**：manage_trial/manage_process/recommend 的 Agent 侧守卫下沉为确定性 service 能力
- **B1**：端口统一 8010/8011（client 默认值 + vite 代理）

**MERGE（第三阶段收敛 Application Service）**：双 BO 引擎、双推荐/观察存储（A3）、双 run trace 归属（A4）、双 TaskScope 副本（B3）。

**DEPRECATE**：PowerShell TUI（文档纠正，无代码）、历史 `chat/skill_router.py` 兼容残留、`agent_skills/` 9 项（按既有处置矩阵归档）、experience_extractor/rule_promotion stub（删除）。

**DEMO_ONLY（显式标注，不污染主链）**：MockWebSearchClient、TGV Demo、domain_packs/crl。

---

## 9. P0-A 前置结论（第二阶段入口，本阶段未实施）

审计确认文献元数据抽取正是用户指出的「第一层」薄弱点，证据：

1. `literature_paper.material / material_grade / process_type / laser_type` 全部是**入库时 regex 直填的 str**（`raw_pdf_loader.py:117-153`），无 `MaterialMention{raw/canonical_id/role(primary_workpiece/substrate/coating/reinforcement/comparison/tool/background_only)/page/section/evidence_span/confidence}` 结构；
2. 无 LLM 语义角色判定环节（diamond 是工件还是刀具、SiC 基体还是增强相，均无答案）；canonicalization 发生在 RAG 查询侧而非入库侧；
3. **无 unknown 协议**：regex 未命中→空串，不存在结构化 `known_match/unknown/known_mismatch` 三分（RAG relaxed_query 仅是降级兜底）；
4. **无 benchmark**：无人工标注集、无 Material exact / multi-label F1 / grade / abstention / evidence-page 指标（`rag_gold_benchmark` 只覆盖 scope 级召回且 gold_chunk_ids 为空）。

因此第二阶段（P0-A）改造范围为：`ultrafast_knowledge/literature`（新增 extractor 中间层）→ `literature_paper` 表结构（mention 表 + role）→ RAG metadata_filter 三分协议 → 标注集与评测脚本。P0-A 前先建立 50~100 篇人工标注集（CFRP/SiC/AlSiC/Diamond/Glass/Ceramic/Metal + 故意困难案例），再动模型与 prompt。

---

## 10. P0-A 实施记录（2026-08-05）

按「先建 Benchmark，再改模型」顺序完成第一阶段改造，全部测试通过、无回归：

### 10.1 Benchmark（先行）
- `ultrafast_laser_memory/benchmarks/literature_metadata/`：标注 schema（README）+ 评测器 `scripts/evaluate_extraction.py`（Material exact / multi-label F1 / grade / process / laser regime / **abstention recall+precision** / evidence-page / unknown-miss rate）
- `gold/annotations.jsonl`：**10 篇真实语料 seed 标注**（玻璃 Bessel 切割、soda-lime ps 切割、金刚石 CRL、金刚石综述、TGV LIDE、TGV 综述、TBC 镍基高温合金多材料、CFRP SPC-I 非激光 NDE、CFRP-钢板胶接双材料、脆硬材料综述），覆盖多材料/综述/非激光/工具-工件/别名等困难案例；目标 50~100 篇由人工扩充
- schema 校验 0 错误；空预测基线输出 abstention_recall=1.0 / unknown_miss_rate=1.0（语义正确）

### 10.2 Extractor V2（`ultrafast_knowledge/literature/extraction/`）
- `schemas.py`：`MaterialMention{raw_text, canonical_material_id, material_grade, role(7 类), page, section, evidence_span, confidence}`、`ProcessMention{role 5 类}`、`PaperMetadata{primary_material, primary_material_grade, primary_process, laser_type, wavelength, pulse_width, geometry}`；**允许 unknown，禁止猜**
- `registry.py`：材料/工艺/几何/激光/牌号/数值模式表（case-insensitive，长特异优先）；工艺/几何用抽取专用 registry，不污染 TaskContext 语义
- `candidates.py`：规则层候选检测（含证据 span + 页码）
- `semantic_roles.py`：LLM 语义角色裁决（严格 JSON、非法 role→unknown、`unknown` 不标记 llm 方法、无 mock）
- `validator.py`：确定性校验（页码越界清除、角色枚举、primary 字段只取 primary_workpiece/substrate/coating/reinforcement）
- `extractor.py`：编排；无 LLM → `rule_only_abstained`（角色全 unknown、primary 空）
- Ontology 扩充（纯增量）：+9 材料（NickelSuperalloy/TBC/Glass/Silicon/Copper/Steel/Aluminum/Epoxy/Sapphire）+ 语料别名（T300→CFRP、sicp、silicon dioxide、Q345B 等）；热障涂层从 ZrO2 移至 TBC

### 10.3 落库与 ingestion 接入
- `literature_mention` 表（kind/canonical_id/role/page/section/evidence_span/method/confidence）+ `literature_paper` 补列（primary_material/primary_material_grade/primary_process/metadata_extraction_status/metadata_extractor_version），沿用 init_db ALTER 幂等模式
- `service.py` ingest 链：PDF 解析→sections→抽取→落库（幂等重写）→chunk metadata 携带 primary_* + mention roles（RAG 过滤可用）
- `get_paper` 返回 mentions

### 10.4 RAG 三分协议（`metadata_filter.py` + `relaxed_query.py`）
- `match_tier`：**known_match → 保留标注（下游 boost）｜unknown → 保留（允许语义检索）｜known_mismatch → 过滤**
- `apply_metadata_filters_three_way`（hybrid_retriever/vector_store/lexical fallback 默认启用），hit 标注 `metadata_match_tiers`
- `evidence_waterfall` 输出 `three_way` 档位统计；`query_rag_relaxed` 记录 tiers，仅当三分后仍无 purpose-eligible 命中才丢 material 过滤兜底

### 10.5 验证
- 新增 35 测试（extractor 16 / RAG 三分 8 / 评测器 7 / 落库 2 + 既有 2 处修正）；agent 侧全量 **183 passed**（无回归）、import-linter 契约 3 passed、根侧 **45 passed**
- 真实 PDF 冒烟：sc04_001 → laser=fs、λ=800nm、脉宽 50fs、Glass 候选 + roles unknown（无 LLM 键正确 abstain）
- ruff：改动文件全过（其余 BLE001 为 ruff 0.16 新默认规则对既有代码的存量告警，非本次引入）

### 10.6 后续（第二阶段剩余）
1. 人工扩标至 50~100 篇并跑出基准数字
2. 配置 LLM Key 后重跑 ingestion → `extracted_with_llm` 路径验证
3. known_match boost 落地（reranker 级或 E2P applicability 权重）
4. mention 级 RAG 过滤（按 section 粒度而非 paper 粒度）
