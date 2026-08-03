# Topic2 验收数据真实性缺口

## 结论

软件闭环可用冻结合成 fixture 验证，但当前仓库不能证明“7 种材料真实实验验证”。冻结版本前必须补充至少 2 种材料的可追溯真实数据，并补齐所有验收材料的设备、批次、激光类型与几何元数据。

## 已核实事实

- 真实源文件材料只有 5 种：AlSiC、CFRP、SiC、ZrO2、Diamond。
- CSV/XLSX 原始列未包含 `equipment_id`、`experiment_batch_id`、`laser_type`。
- 部分激光类型可从脉宽推测，但推测不能替代来源明确的实验元数据，因此未自动写入真实业务库。
- `data/test_fixture/topic2_experiments_v1.csv` 的 7 种材料、18 条记录均显式标记 `is_synthetic=true`。

## 冻结门槛

只有在真实数据导入后 `verified_material_count >= 7`，且元数据来源经人工审核，才能把课题“材料种类不少于 7 种”标记为完成。不得用 `material_count`（包含合成 fixture）替代该结论。
