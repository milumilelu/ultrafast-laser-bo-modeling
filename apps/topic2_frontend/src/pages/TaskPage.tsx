/** 工艺任务：结构化定义 Task Context。每次正式修改都生成新版本。 */

import { useEffect, useState } from 'react'

import type { EquipmentItem, LaserType, MaterialItem, TargetName } from '../api/types'
import { topic2Api } from '../api/topic2'
import { ErrorBanner } from '../components/Banners'
import { StatusBadge } from '../components/StatusBadge'
import { useTaskContextStore } from '../stores/taskContext'
import type { TargetMetric } from '../stores/taskContext'

export function TaskPage() {
  const { context, update } = useTaskContextStore()
  const [materials, setMaterials] = useState<MaterialItem[]>([])
  const [equipment, setEquipment] = useState<EquipmentItem[]>([])
  const [geometryOptions, setGeometryOptions] = useState<string[]>([])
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
    topic2Api
      .experiments()
      .then((result) => {
        const geometries = [...new Set(result.items.map((row) => row.geometry_type))]
        setGeometryOptions(geometries)
      })
      .catch(() => undefined)
  }, [])

  const availableEquipment = equipment.filter(
    (item) => !context.laserType || item.equipment_id.includes(context.laserType.toUpperCase()),
  )

  const save = () => {
    if (!context.materialId || !context.laserType || !context.equipmentId || !context.geometryType) {
      setError('请完整填写：材料 / 激光类型 / 设备 / 加工几何。')
      return
    }
    if (context.targetMetrics.length === 0) {
      setError('请至少选择一个目标质量指标。')
      return
    }
    setError(null)
    const next = update({})
    setSaved(true)
    window.setTimeout(() => setSaved(false), 2500)
    return next
  }

  const setTargets = (target: TargetName, checked: boolean) => {
    const current = context.targetMetrics.map((metric) => metric.target)
    const next = checked
      ? [...current, target]
      : current.filter((item) => item !== target)
    update({ targetMetrics: next.map((item): TargetMetric => ({ target: item })) })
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
                  {item.is_synthetic ? '（合成数据）' : ''}
                </option>
              ))}
            </select>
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
          </div>

          <div className="field">
            <label>设备</label>
            <select
              value={context.equipmentId ?? ''}
              onChange={(event) => update({ equipmentId: event.target.value || null })}
              disabled={!context.laserType}
            >
              <option value="">— 选择设备 —</option>
              {availableEquipment.map((item) => (
                <option key={item.equipment_id} value={item.equipment_id}>
                  {item.equipment_id}（{item.laser_id ?? '—'}）
                </option>
              ))}
            </select>
          </div>

          <div className="field">
            <label>加工几何（Canonical ID，取自数据库）</label>
            <input
              list="geometry-options"
              value={context.geometryType ?? ''}
              placeholder="例如 rectangular_groove"
              onChange={(event) => update({ geometryType: event.target.value || null })}
            />
            <datalist id="geometry-options">
              {geometryOptions.map((geometry) => (
                <option key={geometry} value={geometry} />
              ))}
            </datalist>
          </div>
        </div>

        <div className="field">
          <label>目标质量指标（可多选，首个作为科学计算目标）</label>
          <div className="row">
            {(
              [
                ['depth_um', '深度 depth_um（最大化）'],
                ['roughness_um', '表面粗糙度 roughness_um（最小化）'],
              ] as [TargetName, string][]
            ).map(([target, label]) => (
              <label key={target} style={{ display: 'inline-flex', gap: 6, alignItems: 'center' }}>
                <input
                  type="checkbox"
                  checked={context.targetMetrics.some((metric) => metric.target === target)}
                  onChange={(event) => setTargets(target, event.target.checked)}
                />
                {label}
              </label>
            ))}
          </div>
        </div>

        <div className="row">
          <button className="btn primary" onClick={save}>
            保存任务（升级为 v{context.version + 1}）
          </button>
          <StatusBadge tone="neutral">修改必须由人工确认后生效</StatusBadge>
        </div>
      </div>

      <div className="card">
        <div className="card-title">当前 Task Context</div>
        <ul className="detail-list">
          <li>
            <span className="dl-key">task_context_id</span>
            <span className="dl-value mono">{context.taskContextId}</span>
          </li>
          <li>
            <span className="dl-key">version</span>
            <span className="dl-value mono">v{context.version}</span>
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
            <span className="dl-key">geometry_type</span>
            <span className="dl-value mono">{context.geometryType ?? '—'}</span>
          </li>
          <li>
            <span className="dl-key">target_metrics</span>
            <span className="dl-value mono">
              {context.targetMetrics.length > 0
                ? context.targetMetrics.map((metric) => metric.target).join(', ')
                : '—'}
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
