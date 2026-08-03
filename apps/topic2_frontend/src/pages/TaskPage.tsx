/** 工艺任务：材料 / 激光 / 设备管理 / 加工任务 / 加工目标。
 *  每次正式修改都生成新版本；任务参数随上下文进入 Agent 对话。 */

import { useEffect, useState } from 'react'

import type { EquipmentItem, LaserType, MaterialItem } from '../api/types'
import { topic2Api } from '../api/topic2'
import { ErrorBanner } from '../components/Banners'
import { EquipmentManager } from '../components/EquipmentManager'
import { StatusBadge } from '../components/StatusBadge'
import {
  OBJECTIVE_LABELS,
  OBJECTIVE_OPTIONS,
  PROCESS_TASK_LABELS,
  PROCESS_TASK_OPTIONS,
  processParamLabel,
} from '../lib/canonical'
import { useTaskContextStore } from '../stores/taskContext'
import type { ObjectiveMode, ProcessTaskType } from '../stores/taskContext'

const PROCESS_TASK_PARAM_FIELDS: Record<ProcessTaskType, string[]> = {
  rectangular_groove: ['groove_width_um', 'groove_depth_um'],
  circular_hole: ['hole_diameter_um', 'hole_depth_um'],
  single_line: ['line_width_um', 'cut_depth_um'],
  custom: ['custom_description'],
}

export function TaskPage() {
  const { context, update } = useTaskContextStore()
  const [materials, setMaterials] = useState<MaterialItem[]>([])
  const [equipment, setEquipment] = useState<EquipmentItem[]>([])
  const [error, setError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    topic2Api
      .materials()
      .then((result) => setMaterials(result.items))
      .catch((err) => setError(err instanceof Error ? err.message : '读取材料失败'))
    topic2Api
      .equipment()
      .then((result) => setEquipment(result.items))
      .catch((err) => setError(err instanceof Error ? err.message : '读取设备失败'))
  }, [])

  const compatibleTopic2Equipment = equipment.filter(
    (item) => !context.laserType || item.equipment_id.includes(context.laserType.toUpperCase()),
  )

  const setProcessType = (type: ProcessTaskType) => {
    update({ processType: type, processParams: {} })
  }

  const setProcessParam = (key: string, value: string) => {
    update({ processParams: { ...context.processParams, [key]: value } })
  }

  const save = () => {
    const missing: string[] = []
    if (!context.materialId) missing.push('材料')
    if (!context.laserType) missing.push('激光类型')
    if (!context.equipmentId) missing.push('设备')
    if (!context.processType) missing.push('加工任务')
    if (!context.objective) missing.push('加工目标')
    if (missing.length > 0) {
      setError(`请完整填写：${missing.join(' / ')}。`)
      return
    }
    setError(null)
    update({})
    setSaved(true)
    window.setTimeout(() => setSaved(false), 2500)
  }

  return (
    <div>
      <h1>工艺任务</h1>
      <p className="card-sub">
        通过结构化界面定义加工任务。任务上下文具有全局唯一 ID 与版本号，任何正式修改都会升级版本
        （当前 {context.taskContextId}:v{context.version}），Agent 始终绑定同一版本。
      </p>

      <ErrorBanner message={error} />
      {saved && (
        <div className="warn-banner">
          任务上下文已更新为 {context.taskContextId}:v{context.version}。
        </div>
      )}

      <div className="card">
        <div className="card-title">任务定义</div>
        <div className="grid grid-2">
          <div className="field">
            <label>材料（Canonical ID）</label>
            <select
              value={context.materialId ?? ''}
              onChange={(event) => update({ materialId: event.target.value || null })}
            >
              <option value="">— 选择材料 —</option>
              {materials.map((item) => (
                <option key={item.material} value={item.material}>
                  {item.material}
                  {item.is_synthetic ? '（合成测试数据）' : '（真实加工数据）'}
                </option>
              ))}
            </select>
            <div className="card-sub" style={{ marginBottom: 0, marginTop: 6 }}>
              当前 Topic2 数据库由验收夹具数据填充（is_synthetic=1，data_origin=synthetic_test_fixture），用于保证验收测试确定性；
              仓库根目录的真实加工数据集（AlSiC / CFRP / SiC / ZrO2 / 金刚石 等 CSV）由离线建模管线使用，尚未导入本数据库。
            </div>
          </div>

          <div className="field">
            <label>激光类型</label>
            <select
              value={context.laserType ?? ''}
              onChange={(event) => {
                const laserType = (event.target.value || null) as LaserType | null
                update({ laserType, equipmentId: null })
              }}
            >
              <option value="">— 选择激光类型 —</option>
              <option value="fs">飞秒 fs</option>
              <option value="ps">皮秒 ps</option>
            </select>
            <div className="card-sub" style={{ marginBottom: 0, marginTop: 6 }}>
              激光类型决定可用的 Topic2 实验数据（fs / ps 记录）与设备范围。
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-title">设备管理</div>
        <EquipmentManager selectedId={context.equipmentId} onSelect={(id) => update({ equipmentId: id })} />
        {compatibleTopic2Equipment.length > 0 && (
          <div className="card-sub" style={{ marginBottom: 0, marginTop: 8 }}>
            Topic2 数据库中该激光类型可用的设备（有实验数据）：{compatibleTopic2Equipment.map((item) => item.equipment_id).join('、')}
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-title">加工任务</div>
        <div className="option-cards">
          {PROCESS_TASK_OPTIONS.map((option) => (
            <div
              key={option.value}
              className={`option-card ${context.processType === option.value ? 'selected' : ''}`}
              data-testid={`process-option-${option.value}`}
              onClick={() => setProcessType(option.value)}
            >
              <div className="option-title">
                <input type="radio" name="process-type" checked={context.processType === option.value} onChange={() => undefined} />
                {option.label}
              </div>
              <div className="option-desc">{option.description}</div>
            </div>
          ))}
        </div>

        {context.processType && context.processType !== 'custom' && (
          <div className="grid grid-2" style={{ marginTop: 14 }}>
            {PROCESS_TASK_PARAM_FIELDS[context.processType].map((key) => (
              <div className="field" key={key}>
                <label>{processParamLabel(key)}</label>
                <input
                  type="number"
                  value={String(context.processParams[key] ?? '')}
                  placeholder="按实际任务填写"
                  onChange={(event) => setProcessParam(key, event.target.value)}
                />
              </div>
            ))}
          </div>
        )}

        {context.processType === 'custom' && (
          <div style={{ marginTop: 14 }}>
            <div className="field">
              <label>任务描述（将随 Task Context 提供给 Agent）</label>
              <textarea
                rows={3}
                value={String(context.processParams.custom_description ?? '')}
                placeholder="例如：在 CFRP 表面加工 5×5mm 阵列微孔，孔径 200μm…"
                onChange={(event) => setProcessParam('custom_description', event.target.value)}
              />
            </div>
            <div className="card-sub">
              自定义任务的参数通过右侧 Agent 对话进一步说明与确认；科学计算仍以 Task Context 中的结构化字段为准。
            </div>
          </div>
        )}
      </div>

      <div className="card">
        <div className="card-title">加工目标</div>
        <div className="option-cards">
          {OBJECTIVE_OPTIONS.map((option) => (
            <div
              key={option.value}
              className={`option-card ${context.objective === option.value ? 'selected' : ''}`}
              data-testid={`objective-option-${option.value}`}
              onClick={() => update({ objective: option.value as ObjectiveMode })}
            >
              <div className="option-title">
                <input
                  type="radio"
                  name="objective"
                  checked={context.objective === option.value}
                  onChange={() => undefined}
                />
                {option.label}
              </div>
              <div className="option-desc">{option.description}</div>
            </div>
          ))}
        </div>
        <div className="card-sub" style={{ marginBottom: 0, marginTop: 8 }}>
          加工目标映射为科学计算目标：质量优先 → roughness_um 最小化；效率优先 → depth_um 最大化（由 Topic2 Backend 执行）。
        </div>
      </div>

      <div className="row">
        <button className="btn primary" onClick={save}>
          保存任务（升级为 v{context.version + 1}）
        </button>
        <StatusBadge tone="neutral">修改必须由人工确认后生效</StatusBadge>
      </div>

      <div className="card" style={{ marginTop: 16 }}>
        <div className="card-title">当前 Task Context</div>
        <ul className="detail-list">
          <li>
            <span className="dl-key">task_context_id / version</span>
            <span className="dl-value mono">{context.taskContextId} : v{context.version}</span>
          </li>
          <li>
            <span className="dl-key">material_id</span>
            <span className="dl-value mono">{context.materialId ?? '—'}</span>
          </li>
          <li>
            <span className="dl-key">laser_type</span>
            <span className="dl-value mono">{context.laserType ?? '—'}</span>
          </li>
          <li>
            <span className="dl-key">equipment_id</span>
            <span className="dl-value mono">{context.equipmentId ?? '—'}</span>
          </li>
          <li>
            <span className="dl-key">process_type（加工任务）</span>
            <span className="dl-value mono">
              {context.processType ? `${PROCESS_TASK_LABELS[context.processType]} / ${context.processType}` : '—'}
            </span>
          </li>
          <li>
            <span className="dl-key">process_params（任务参数）</span>
            <span className="dl-value mono">
              {Object.keys(context.processParams).length > 0
                ? JSON.stringify(context.processParams)
                : '—'}
            </span>
          </li>
          <li>
            <span className="dl-key">objective（加工目标）</span>
            <span className="dl-value mono">
              {context.objective ? `${OBJECTIVE_LABELS[context.objective]} / ${context.objective}` : '—'}
            </span>
          </li>
          <li>
            <span className="dl-key">updated_at</span>
            <span className="dl-value mono">{context.updatedAt}</span>
          </li>
        </ul>
      </div>
    </div>
  )
}
