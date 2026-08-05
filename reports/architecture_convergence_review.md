# P0-A / P0-B 收敛修复记录

日期：2026-08-05

## 当前结论

除用户明确排除的“第 5 点：扩充 50–100 篇人工标注 benchmark 并建立质量阈值”外，审计发现的 P0 问题已经完成代码修复和回归验证。

正式主链现定义为：

```text
TaskContext（Topic2 版本化）
  → Literature ingestion / OCR
  → Metadata Extractor V2
  → canonical paper/chunk metadata
  → RAG / Scientific Analysis
  → review / governance
  → E2P 签发 GovernedPriorArtifact
  → model policy / persisted model
  → Topic2 BO recommendation
  → Topic2 workflow / observation
```

Agent 服务是知识、对话与解释 sidecar。它不再拥有正式 BO、推荐、试切、正式加工或观测的持久化真值。

## 已修复

### P0-A：文献入口

- `literature_paper` 使用显式列 INSERT，消除迁移后 37 列表与旧 32 值写入错位。
- 抽取状态统一为 `metadata-extractor-v2` 协议；LLM 成功计数不再使用错误状态键。
- LLM 明确 unknown/null 时清除未验证的规则猜测；unknown 不再被 legacy 字段覆盖。
- mention ID 绑定 paper/page/section/evidence span，occurrence 级去重，避免跨页覆盖。
- PDF 与 structured card 均按单篇事务执行；失败记录明确 stage，回滚后计数不虚增。
- `needs_ocr` 已接入 PaddleOCR 恢复链；依赖不可用或失败时持久化 `ocr_retryable` 和原因，后续可重试。
- 新增幂等、分批、可恢复、带旧值快照与 ledger 的 `metadata_backfill`；支持 dry-run、checkpoint、chunk 原子重建及提交后 reindex。
- canonical `primary_material / primary_material_grade / primary_process / year` 已进入 chunk、lexical/vector index、三分过滤、alias boost、rerank 和 waterfall 统计。

### P0-B：主链与治理

- BO 只消费 canonical `GovernedPriorArtifact`。直接 `Evidence[]`、裸 `prior_spec` 均被契约拒绝。
- artifact 会校验服务器签发记录、scope、内容哈希、review IDs、approval trace 和实时 verifier；验证设施不可用时 fail closed。
- 无 artifact 的 Vanilla BO 保持可用；设备边界仍是唯一硬约束，prior 只改变排序。
- `model_policy_run_id` 的候选集实际传给训练；`model_id` 会加载持久化 GPR，校验数据集、材料、目标和完整科学 scope，禁止静默重新拟合或忽略模型身份。
- TaskContext 增加服务端不可变版本与 active pointer；前端以 150 ms debounce 同步浏览器投影。
- Topic2 新增 append-only process observation 与带乐观版本的 trial/formal workflow 状态机；启动物理执行强制 scoped human approval。
- Agent 的 legacy BO、本地 recommendation、trial/process、learning 写入路径已撤销；正式请求通过 8010 Topic2 HTTP boundary，边界不可用时失败关闭。
- 生产 API 不再暴露持久化 TGV demo；persistent demo 仅允许显式环境开关和隔离数据库。Web bootstrap 不再隐式使用 mock source，无真实 client 时返回 503。
- 端口统一为 Topic2 `8010`、Agent `8011`，前端代理、客户端、CORS、配置和操作文档一致。

## 验证事实

- Root acceptance/integration/unit/contract：54 passed。
- Agent 全量：205 passed。
- Frontend：42 passed；TypeScript/Vite production build 成功。
- import-linter：7 kept，0 broken。
- Metadata backfill 真实库 dry-run：选中 25 篇，`has_more=true`，无内容写入。

## 有意保留的限制

1. 第 5 点未实施：未扩充人工标注集，也未设 extraction quality gate；这是用户明确排除项。
2. 未执行真实全量 metadata backfill。当前只完成 dry-run；在无真实 LLM 配置时强行回填只会产生大批正确 abstain，不能证明语义质量。
3. Topic2 优化目前只接受能返回校准不确定性的持久化 GPR；非 GPR 模型会明确拒绝，不做伪造 uncertainty 的降级。
4. 未在本机用真实 PaddleOCR 模型跑扫描 PDF；已覆盖 provider 可用与依赖缺失的两条自动化路径。

## 2026-08-05 晚：人工标注集扩至 51 篇（用户指令恢复实施第 5 点）

- 三轮标注：10 seed（首轮）+ 18（round2）+ 23（round3）= 51 篇，AI 逐篇语义裁决并附 notes/证据页，schema 校验 0 错误
- 覆盖：玻璃/Bessel 系列 6、金刚石 CRL/石墨电极/X 射线相变 6、TBC 镍基气膜孔 5、TGV 3、胶接/增材/回收/碰撞等非激光 9、综述 5、标准文档 1、微晶玻璃 1
- 困难案例：fs+ps 双体制（laser→unknown）、ms 体制（枚举外）、X 射线脉宽误报（08/09 arxiv）、摘要引用参数非本文（IN792）、ECSS 标准文档、SiOx/微晶玻璃/聚氨酯无 canonical→abstain
- rule-only 基线（51 篇实测）：laser_regime 0.75~0.90、evidence_page 0.39~0.54；primary 全 abstain → LLM 角色层为下一步必要输入
- 备注：Cu 基板微结构论文因 Windows 文件名编码无法解析（PyMuPDF no such file），已记录待手动重命名后补充

## 2026-08-05 深夜：全语料标注完成（gold 203 篇）

- 全量抽取 161 篇（139 成功 + 22 失败：15 特殊字符名已用 ASCII 副本法补提关键篇、6 扫描件、1 其他）；
  最终去重后 gold 达 203 篇（10 seed + 18 + 23 + 152 全量批次 1-13）
- 构成：综述 20、材料 abstain 44；材料 Glass 46/NickelSuperalloy 31/Diamond 24/CFRP 24/TBC 21；
  体制 fs 75/ps 14/uv 3/ns 2/unknown 109（多体制或非激光）
- 覆盖困难案例：ms/CO2/CO 激光（枚举外→unknown）、双体制（fs+ps）、X 射线脉冲/荧光峰/粗糙度
  误报波长（08/09/11/29 arxiv、SiC CRL 186nm 等）、牌号（IN792/CMSX4/René N5/DD6/DZ125/
  Inconel 718/AA7075/T300/Q345B/AF32/BF33/LAS）、无 canonical abstain（hBN/Ge/SiOx/碲酸盐/
  微晶玻璃已新增 GlassCeramic）、非激光论文 30+（NDE/土木/气动/力学/计量/模拟/标准文档）
- 建议后续：新增 Germanium / HexagonalBoronNitride canonical；welding 工艺 id；Cu 论文原文件
  保留 ASCII 副本供溯源
