# Topic2 Backend API v1

基地址：`http://127.0.0.1:8010/api/v1`

核心接口：

- `GET /health`
- `GET /materials`
- `GET /equipment`
- `GET /experiments`
- `GET /experiments/export`
- `POST /experiments/import`
- `PUT /experiments/{experiment_id}`
- `POST /parameter-identification/run`
- `GET /parameter-identification/{run_id}`
- `POST /models/train`
- `POST /models/evaluate`
- `GET /models`
- `GET /models/{model_id}`
- `POST /e2p/evidence/compile`
- `POST /e2p/model-policy`
- `GET /e2p/runs/{run_id}`
- `POST /optimization/recommend`
- `GET /optimization/{run_id}`
- `GET /database/statistics`
- `GET /runs`（可选 `?run_type=` 过滤，返回 run 摘要列表）
- `GET /runs/{run_id}`（返回完整 run 记录，含 `payload` 清单）

精确请求/响应 Schema 以运行时 `/docs` 和 `/openapi.json` 为准。粗糙度值存在时必须同时提供 `roughness_type=Sa|Ra`，禁止静默合并。

`/runs` 系列接口为 Web 前端“运行记录”页新增的只读接口；生产构建后的前端静态资源由 Backend 挂载于 `/`（`apps/topic2_frontend/dist` 存在时生效）。
