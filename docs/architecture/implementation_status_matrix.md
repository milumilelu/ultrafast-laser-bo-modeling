# Final implementation status matrix

Status is based on executable code, tests, Demo replay and final measurements. It does not infer implementation from filenames.

| Capability | Status | Evidence | Current limitation |
|---|---|---|---|
| BO | implemented | Real GPR/Matern RecommendationService; cold/hybrid/data-driven tests; legacy facade | `<10` validated samples uses conservative rule mode |
| Chat/Router | implemented | Persistent sync/NDJSON chat, rule/manual/session routing, Mock/external adapters | Legacy chat service remains for compatibility alongside formal Runtime |
| Agent Runtime | implemented | AgentRuntime, ToolRegistry, EventBus, timeout/retry/cancel, parallel groups, terminal events | Modular monolith, not distributed execution |
| Skill guidance | implemented | 6 optional guidance descriptors; Runtime tools remain independently available | Guidance is non-binding and does not define permissions or an exact trajectory |
| Domain Packs | implemented | CRL/TGV/film-cooling/cover-glass/surface-texturing tests | Additional processes are future packs |
| Equipment Memory | implemented | Profiles, immutable revisions, active bounds, override validation | User must provide/calibrate real equipment values |
| RAG/Literature | implemented | 8,512 corpus chunks, hybrid retrieval, vector-matrix/revision cache, FTS fallback, citations | OCR/visual formula understanding excluded |
| Canonical Ontology / Semantic Scope | implemented | `ultrafast_shared/ontology`: 材料/工艺/激光/目标别名 → Canonical ID；RAG 查询与 metadata 过滤统一 canonical；CFRP 中英文别名回归测试 | 别名表需要随语料扩展 |
| RAG Gold Benchmark | implemented | `benchmarks/rag_gold_benchmark.jsonl` 10 条种子问题 + scope Recall@K runner；schema 测试 | 回答层指标（Ragas）后续接入 |
| E2P Core (`ultrafast_e2p`) | implemented | EvidenceClaim(semantic_role)/EvidenceBundle/ApplicabilityReport/PriorSpec；compiler/applicability/model_policy/soft_prior/conflict/prior_compiler；BO 不再自行编译知识（唯一 Prior authority） | 参数先验/层次贝叶斯为后续版本 |
| E2P Soft Search Prior | implemented | Agent BO 的 approved prior 由硬缩 bounds 改为 soft prior（机器边界仍是唯一硬约束）；越界 prior 记录 ignored 而非报错 | 科研版 prior-augmented acquisition 后续 |
| Knowledge Candidate/Review | implemented | Candidate review plus KnowledgeUseGate, scoped approval/reuse/revoke and append-only actions | Single-user workflow, no RBAC |
| Process Memory | implemented | Structured retrieval of experiments, approved BO samples, validated rules and reviewed experience with provenance | Literature RAG remains a separate optional source |
| Human-governed learning | implemented | Result recording creates BO/knowledge candidates; explicit BO approval materializes a training sample | No automatic RAG/rule/sample promotion; model activation remains separate |
| Trial Cut | implemented | skip/simple/full API, 5/9-point matrices, result evaluation and formal unlock | No real machine execution |
| Execution Trace | implemented | Monotonic AgentEvent persistence/NDJSON, redaction, duration/cache/retry/fallback | Only public summaries, never hidden reasoning |
| PowerShell TUI | implemented | Normal/Research/Debug folds, evidence/trial/approval/latency cards | No Web GUI |
| FastAPI | implemented | 11 split routers plus compatibility import; architecture/API tests | Runs in-process as modular monolith |
| Demo Mode | implemented | Deterministic offline TGV replay exits 0 | Fixture measurements are simulated and labelled |
| Doctor | implemented | Python/dependency/config/DB/migration/write/port/equipment/RAG/LLM/BO/fixture checks | LLM check is offline configuration, not an external call |
| Task Report | implemented | Auditable Markdown/JSON with evidence, trial, review, BO, clipping and timings | Generated reports remain local/ignored |
| Versioned migrations | implemented | Ordered 0001–0005, atomic/idempotent tests | Rollback restores a backup rather than destructive down-migrations |

The Phase 0 matrix is preserved by Git tag `pre-agent-refactor` and the baseline reports.

