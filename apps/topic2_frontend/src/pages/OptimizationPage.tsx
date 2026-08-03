/** 工艺优化：设置参数允许范围 → Backend 执行 GP-UCB（E2P Soft Prior / Vanilla 对照）。 */

import { useCallback, useEffect, useMemo } from 'react'

import { topic2Api } from '../api/topic2'
import { ErrorBanner, EmptyState } from '../components/Banners'
import { OptimizationResultPanel } from '../components/OptimizationResultPanel'
import { StatusBadge } from '../components/StatusBadge'
import { defaultBoundsFromRows } from '../lib/params'
import type { CoreParameter, ParameterBounds } from '../lib/params'
import { taskContextToScope } from '../lib/scope'
import { parameterLabel } from '../lib/canonical'
import { usePageContextStore } from '../stores/pageContext'
import { useScienceStore } from '../stores/science'
import { useTaskContextStore } from '../stores/taskContext'
import { useState } from 'react'

const CORE_ORDER: CoreParameter[] = [
  'pulse_width_ps',
  'frequency_kHz',
  'hatch_spacing_um',
  'passes',
  'scan_speed_mm_s',
]

export function OptimizationPage() {
  const context = useTaskContextStore((state) => state.context)
  const setActiveRun = usePageContextStore((state) => state.setActiveRun)
  const setQuickActions = usePageContextStore((state) => state.setQuickActions)
  const {
    optimization,
    optimizationLoading,
    optimizationError,
    experiments,
    dataProfile,
    setOptimization,
  } = useScienceStore()
  const [bounds, setBounds] = useState<Record<CoreParameter, ParameterBounds> | null>(null)

  useEffect(() => {
    if (!bounds && experiments.length > 0) {
      setBounds(
        defaultBoundsFromRows(experiments.map((row) => row as unknown as Record<string, unknown>)),
      )
    }
  }, [experiments, bounds])

  const boundsInitialized = useMemo(
    () => bounds !== null && CORE_ORDER.every((name) => bounds[name] !== undefined),
    [bounds],
  )

  const updateBound = useCallback((name: CoreParameter, side: 'lower' | 'upper', value: number) => {
    setBounds((current) => {
      if (!current) return current
      return { ...current, [name]: { ...current[name], [side]: value } }
    })
  }, [])

  const runOptimization = useCallback(() => {
    let scope
    try {
      scope = taskContextToScope(context)
    } catch (error) {
      setOptimization(null, error instanceof Error ? error.message : '任务不完整')
      return
    }
    if (!boundsInitialized || !bounds) {
      setOptimization(null, '参数允许范围未初始化，请先在工艺数据库加载实验数据。')
      return
    }
    const valid = CORE_ORDER.every((name) => bounds[name].lower < bounds[name].upper)
    if (!valid) {
      setOptimization(null, '存在下界 ≥ 上界的参数范围，请修正。')
      return
    }
    setOptimization(null, null, true)
    topic2Api
      .recommend({ scope, machine_bounds: { ...bounds }, evidence: [] })
      .then((result) => {
        setOptimization(result)
        setActiveRun(result.run_id)
      })
      .catch((error) =>
        setOptimization(null, error instanceof Error ? error.message : '优化失败'),
      )
  }, [context, boundsInitialized, bounds, setOptimization, setActiveRun])

  useEffect(() => {
    if (optimization) {
      setQuickActions([
        { label: '解释推荐参数', prompt: `请解释 run_id=${optimization.run_id} 的推荐参数与预测区间。` },
        { label: '比较 Vanilla 与 E2P', prompt: `请基于 run_id=${optimization.run_id} 对比 Vanilla 与 E2P 推荐结果及其差异原因。` },
        { label: '下一步建议', prompt: `基于 run_id=${optimization.run_id}，下一轮实验最值得验证什么？` },
      ])
    } else {
      setQuickActions([])
    }
    return () => setQuickActions([])
  }, [optimization, setQuickActions])

  const scopeSummary = context.targetMetrics[0]
    ? context.targetMetrics[0].target === 'depth_um'
      ? '深度最大化（Backend 按深度上界寻优）'
      : '粗糙度最小化（Backend 按粗糙度下界寻优）'
    : '未定义'

  return (
    <div>
      <h1>工艺优化</h1>
      <p className="card-sub">
        基于当前 Task Context（{context.taskContextId}:v{context.version}）与所选模型执行
        GP-UCB 优化。E2P Evidence → PriorSpec 由 E2P Service 确定性生成；结果全部来自 Backend。
      </p>

      <ErrorBanner message={optimizationError} />

      <div className="card">
        <div className="card-title">优化配置</div>
        <div className="row" style={{ marginBottom: 12 }}>
          <StatusBadge tone="info">目标：{scopeSummary}</StatusBadge>
          <StatusBadge tone="neutral">
            数据：{dataProfile ? `${dataProfile.n_samples} 样本 / ${dataProfile.n_unique_designs} 组合` : '未加载'}
          </StatusBadge>
        </div>
        {bounds ? (
          <table className="table">
            <thead>
              <tr>
                <th>参数</th>
                <th>下界</th>
                <th>上界</th>
              </tr>
            </thead>
            <tbody>
              {CORE_ORDER.map((name) => (
                <tr key={name}>
                  <td>{parameterLabel(name)}</td>
                  <td>
                    <input
                      type="number"
                      step="any"
                      value={bounds[name].lower}
                      onChange={(event) => updateBound(name, 'lower', Number(event.target.value))}
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      step="any"
                      value={bounds[name].upper}
                      onChange={(event) => updateBound(name, 'upper', Number(event.target.value))}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <div className="empty-state">
            参数范围将根据当前任务实际数据自动生成（可在工艺数据库页加载数据后刷新）。
          </div>
        )}
        <div className="row" style={{ marginTop: 12 }}>
          <button className="btn primary" onClick={runOptimization} disabled={optimizationLoading}>
            {optimizationLoading ? (
              <>
                <span className="spinner" /> Backend 优化中…
              </>
            ) : (
              '执行工艺优化（Vanilla + E2P）'
            )}
          </button>
        </div>
      </div>

      {optimization && (
        <div className="card">
          <div className="card-title">工艺推荐结果</div>
          <OptimizationResultPanel result={optimization} />
        </div>
      )}

      {!optimization && !optimizationLoading && !optimizationError && (
        <EmptyState message="尚未执行优化。完成后将展示推荐参数、预测区间、约束状态与 E2P/Vanilla 对照。" />
      )}
    </div>
  )
}
