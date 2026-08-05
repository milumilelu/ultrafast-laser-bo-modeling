# AGENTS.md — 工作约定

## 服务启动（每轮任务完成后必须执行）
每次完成任何开发/修复/验证工作后，**必须自动启动前端**并验证在线，不需要用户提醒：

1. 杀掉全部 `python` 进程（`Get-Process python | Stop-Process -Force`）
2. 启动双服务（`-WindowStyle Hidden`）——**端口固定 8010/8011**（避开 codex-runtime 守护抢占的 8000/8002）：
   - Topic2 后端（托管 UI + API）：`PYTHONPATH=<根目录>; <根目录>\.venv\Scripts\python.exe -m uvicorn apps.topic2_backend.main:app --host 127.0.0.1 --port 8010`（工作目录=根目录）
   - Agent 服务：`PYTHONPATH=<根目录>\ultrafast_laser_memory\src; <根目录>\ultrafast_laser_memory\.venv\Scripts\python.exe -m uvicorn ultrafast_app.api.main:app --host 127.0.0.1 --port 8011`（工作目录=`ultrafast_laser_memory`）
3. 轮询健康检查（≤25 次 × 3s）直到 `http://127.0.0.1:8010/api/v1/health` 与 `/agent-api/health` 均 `ok`
4. 报告 `ready=True` 与 UI 可访问（`Invoke-WebRequest http://127.0.0.1:8010/` = 200）
5. Agent 代理目标（Topic2 后端 `AGENT_PROXY_TARGET`）默认 `http://127.0.0.1:8011`

## 环境与命令
- 根 venv：`<根目录>\.venv`；agent venv：`<根目录>\ultrafast_laser_memory\.venv`
- 测试：根=`<根目录>\.venv\Scripts\python.exe -m pytest tests/acceptance tests/integration tests/unit tests/contract`；agent=`<agent venv python> -m pytest tests`（均设 `PYTHONUTF8=1` 防 GBK）；前端=`npm test` + `npm run build`（`apps/topic2_frontend`）
- 契约：`lint-imports.exe`（agent 目录）须 `7 kept, 0 broken`；ruff 对改动文件须通过
- 推送：每次完成后 `git push origin main`（网络不稳时重试；提交先本地落盘）

## 架构红线（不得破坏）
- `GovernedPriorArtifact` 是 BO 消费 prior 的唯一容器；裸 `prior_spec` dict 无应用路径
- E2P 是科学知识唯一编译入口；e2p 保持 leaf 契约（不依赖 knowledge/physics/shared）
- 设备硬边界唯一硬约束；prior 只改变候选排序
- approval ≠ strength；LLM 科学精读无 mock 降级（无 Key 时 503 + 配置指引）
- 科学分析链：Source-level Map → Structured Reduce → Selective Critic；Source Map 结果必须缓存
- 物理特征缺输入（如 spot radius）→ unavailable 带原因，不静默假设
