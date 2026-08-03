# Topic2 E2P-Lite Architecture

```text
Topic3 Agent
    -> packages.topic2_client (HTTP only)
        -> apps.topic2_backend.api
            -> apps.topic2_backend.service
                -> packages.process_contracts
                -> packages.process_data
                -> packages.parameter_identification
                -> packages.process_modeling
                -> packages.e2p
                -> packages.process_optimization
```

反向依赖被禁止：`apps.topic2_backend` 与 `packages/*` 不导入 Topic3、Agent、RAG 或 LLM 模块。

模型最终选择只依据同一 `parameter_combination_id` Group-CV 下的 RMSE、MAE、R2。E2P Model Policy 仅输出候选、偏好和需求，不决定最终模型。

机器能力边界只由 `machine_bounds` 决定；approved Evidence 只能生成平滑 soft search prior，区间外分数有限且非零概率。Evidence 权重按 strong/medium/weak 固定规则映射，并按 `n_unique_designs` 衰减。
