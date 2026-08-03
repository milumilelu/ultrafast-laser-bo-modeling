# Topic2 Backend v1.0 Test

## 结论

该发布包可在无 Agent、无 LLM/RAG、无 API Key、无互联网运行时依赖的条件下启动。首次启动会从冻结 CSV 初始化本地 SQLite 验收库。

冻结 fixture 仅用于软件机制验收，18 条记录均标记为 `synthetic_test_fixture`；不得作为“7 种材料真实实验验证”的证据。仓库当前只有 5 种真实材料源文件，且缺少设备、批次和显式 fs/ps 元数据。

## 安装

在有依赖安装条件的环境中执行一次：

```powershell
python -m pip install -r deploy/topic2_test/requirements.lock
```

第三方离线环境应预先按该 lock 文件准备 wheel 包；服务运行本身不访问互联网。

## 一条命令启动

Windows：

```powershell
deploy\topic2_test\start_topic2_backend.bat
```

Linux/macOS：

```bash
sh deploy/topic2_test/start_topic2_backend.sh
```

启动后访问：

- Swagger: <http://127.0.0.1:8002/docs>
- Health: <http://127.0.0.1:8002/api/v1/health>
- Statistics: <http://127.0.0.1:8002/api/v1/database/statistics>

## 验收测试

```powershell
python -m pytest -q tests/unit tests/integration tests/contract tests/acceptance
```

结构化报告输出到 `outputs/topic2_acceptance/`，每次运行的独立追溯文件位于 `outputs/topic2_acceptance/runs/<run_id>/`。

生成完整冻结报告包：

```powershell
python scripts/run_topic2_acceptance.py
```

## 冻结项

- API 版本：`topic2-backend-v1.0-test`
- 数据库 Schema：`topic2-db-v1`
- fixture 版本：`topic2-fixture-v1`
- fixture 文件与规范化数据 hash：见 `database_manifest.json`
- 固定随机种子：42
