/** 参数辨识 V2：raw / physics / hybrid 三模式 + 设备光学属性 + 双排名输出。
 *  物理特征由 Physics Feature Engine 构建（缺 spot radius 等属性时如实显示
 *  unavailable 与原因，不静默假设）。 */

import { useCallback, useEffect, useState } from 'react'

import { agentApi } from '../api/agent'
import { topic2Api } from '../api/topic2'
import { ErrorBanner, EmptyState } from '../components/Banners'
import { DataProfileCard } from '../components/DataProfileCard'
import { ParameterImportanceChart } from '../components/ParameterImportanceChart'
import { StatusBadge } from '../components/StatusBadge'
import { effectClass, effectLabel, formatNumber } from '../lib/format'
import { objectiveLabel, parameterLabel } from '../lib/canonical'
import { taskContextToScope } from '../lib/scope'
import { useScopeExperiments } from '../lib/scopeData'
import { usePageContextStore } from '../stores/pageContext'
import { useScienceStore } from '../stores/science'
import { useTaskContextStore } from '../stores/taskContext'

type Mode = 'raw' | 'physics' | 'hybrid'

interface V2Result {
  mode: Mode
  target: string
  cv_strategy: string
  controllable_ranking: {
    feature: string
    importance: number
    effect_direction: string
    rank: number
  }[]
  mechanism_ranking: {
    feature: string
    importance: number
    effect_direction: string
    rank: number
  }[]
  mechanism_group_importance: Record<string, number>
  feature_build?: {
    available_features: string[]
    unavailable_features: string[]
    missing_device_properties: string[]
  }
  claim_boundary?: string
}

export function IdentificationPage() {
  const context = useTaskContextStore((state) => state.context)
  const setActiveRun = usePageContextStore((state) => state.setActiveRun)
  const setQuickActions = usePageContextStore((state) => state.setQuickActions)
  const { identification, identificationLoading, identificationError, dataProfile, setIdentification } =
    useScienceStore()
  const { gates, loading, experiments } = useScopeExperiments()

  const [mode, setMode] = useState<Mode>('raw')
  const [v2Result, setV2Result] = useState<V2Result | null>(null)
  const [v2Loading, setV2Loading] = useState(false)
  const [v2Error, setV2Error] = useState<string | null>(null)
  const [spotRadius, setSpotRadius] = useState('')
  const [thermalDiffusivity, setThermalDiffusivity] = useState('')
  const [ablationThreshold, setAblationThreshold] = useState('')

  useEffect(() => {
    const top = v2Result?.controllable_ranking?.[0]?.feature ?? identification?.results?.[0]?.parameter ?? ''
    if (top || v2Result) {
      setQuickActions([
        {
          label: '让 Agent 解释结果',
          prompt: `请解释参数辨识结果（mode=${v2Result?.mode ?? 'v1'}）中可控参数与机理特征的重要性与作用方向。`,
        },
        { label: '为什么这个参数最重要？', prompt: `为什么 ${top} 排名第一？请基于真实结果解释。` },
      ])
    } else {
      setQuickActions([])
    }
    return () => setQuickActions([])
  }, [v2Result, identification, setQuickActions])

  const runIdentificationV1 = useCallback(() => {
    let scope
    try {
      scope = taskContextToScope(context)
    } catch (error) {
      setIdentification(null, error instanceof Error ? error.message : '任务不完整')
      return
    }
    setIdentification(null, null, true)
    topic2Api
      .runParameterIdentification(scope)
      .then((result) => {
        setIdentification(result)
        setActiveRun(result.run_id)
      })
      .catch((error) =>
        setIdentification(null, error instanceof Error ? error.message : '参数辨识失败'),
      )
  }, [context, setIdentification, setActiveRun])

  const runIdentificationV2 = useCallback(() => {
    let scope
    try {
      scope = taskContextToScope(context)
    } catch (error) {
      setV2Error(error instanceof Error ? error.message : '任务不完整')
      return
    }
    const rows = experiments.map((row) => ({ ...row }) as unknown as Record<string, unknown>)
    const deviceProperties: Record<string, { value: number; unit: string }> = {}
    if (spotRadius.trim()) {
      deviceProperties.spot_radius_um = { value: Number(spotRadius), unit: 'um' }
    }
    if (thermalDiffusivity.trim()) {
      deviceProperties.thermal_diffusivity_m2_s = { value: Number(thermalDiffusivity), unit: 'm2/s' }
    }
    if (ablationThreshold.trim()) {
      deviceProperties.ablation_threshold_J_m2 = { value: Number(ablationThreshold), unit: 'J/cm2' }
    }
    setV2Loading(true)
    setV2Error(null)
    agentApi
      .runIdentificationV2({
        rows,
        target: scope.target,
        mode,
        device_properties: deviceProperties,
      })
      .then((result) => setV2Result(result as unknown as V2Result))
      .catch((error) =>
        setV2Error(error instanceof Error ? error.message : '参数辨识 V2 失败'),
      )
      .finally(() => setV2Loading(false))
  }, [context, experiments, mode, spotRadius, thermalDiffusivity, ablationThreshold])

  const featureBuild = v2Result?.feature_build

  return (
    <div>
      <h1>参数辨识</h1>
      <p className="card-sub">
        基于当前 Task Context（{context.taskContextId}:v{context.version}）。V1 为可控参数
        辨识；V2 支持 raw / physics / hybrid 三模式与双排名（可控参数 + 机理特征），
        物理特征由公式引擎构建。
      </p>

      <div className="row" style={{ marginBottom: 16 }}>
        <button
          className="btn primary"
          onClick={runIdentificationV1}
          disabled={identificationLoading || loading || !gates?.identification}
          title={
            gates?.identification
              ? undefined
              : '当前 scope 数据不足（参数辨识需 ≥4 样本 / ≥2 独立设计）'
          }
        >
          {identificationLoading ? (
            <>
              <span className="spinner" /> Backend 计算中…
            </>
          ) : (
            '运行参数辨识（V1 可控参数）'
          )}
        </button>
        <StatusBadge tone="neutral">
          加工目标：{context.objective ? objectiveLabel(context.objective) : '未定义'}
        </StatusBadge>
        <StatusBadge tone={gates?.identification ? 'ok' : 'warn'}>
          当前 scope 数据：{dataProfile ? `${dataProfile.n_samples} 样本 / ${dataProfile.n_unique_designs} 设计` : '—'}
        </StatusBadge>
      </div>

      <div className="card">
        <div className="card-title">参数辨识 V2：三模式 + 物理特征工程</div>
        <div className="row" style={{ marginBottom: 12 }}>
          {(['raw', 'physics', 'hybrid'] as Mode[]).map((value) => (
            <label key={value} style={{ marginRight: 16 }}>
              <input
                type="radio"
                name="mode"
                value={value}
                checked={mode === value}
                onChange={() => setMode(value)}
              />
              {value === 'raw' ? 'raw（仅可控参数）' : value === 'physics' ? 'physics（仅机理特征）' : 'hybrid（混合）'}
            </label>
          ))}
        </div>
        {mode !== 'raw' && (
          <div className="row" style={{ marginBottom: 12, gap: 12, flexWrap: 'wrap' }}>
            <label>
              spot_radius_um（1/e² 半径，与 spot_definition 成对）
              <input
                type="number"
                step="0.1"
                value={spotRadius}
                placeholder="如 10"
                onChange={(event) => setSpotRadius(event.target.value)}
                style={{ marginLeft: 8 }}
              />
            </label>
            <label>
              thermal_diffusivity_m2_s
              <input
                type="number"
                step="1e-7"
                value={thermalDiffusivity}
                placeholder="如 0.000001"
                onChange={(event) => setThermalDiffusivity(event.target.value)}
                style={{ marginLeft: 8 }}
              />
            </label>
            <label>
              ablation_threshold_J/cm2
              <input
                type="number"
                step="0.01"
                value={ablationThreshold}
                placeholder="如 0.82"
                onChange={(event) => setAblationThreshold(event.target.value)}
                style={{ marginLeft: 8 }}
              />
            </label>
          </div>
        )}
        <button
          className="btn"
          onClick={runIdentificationV2}
          disabled={v2Loading || loading || !gates?.identification}
          title="三模式参数辨识：物理特征由公式引擎构建，缺设备属性时如实显示 unavailable"
        >
          {v2Loading ? (
            <>
              <span className="spinner" /> 特征构建 + 辨识中…
            </>
          ) : (
            '运行参数辨识 V2'
          )}
        </button>
        {featureBuild && (
          <div style={{ marginTop: 8, fontSize: 13 }}>
            <StatusBadge tone={featureBuild.available_features.length > 0 ? 'ok' : 'warn'}>
              物理特征可用：{featureBuild.available_features.length}
            </StatusBadge>{' '}
            {featureBuild.missing_device_properties.length > 0 && (
              <StatusBadge tone="warn">
                缺失属性：{featureBuild.missing_device_properties.join(', ')}
              </StatusBadge>
            )}
            {featureBuild.unavailable_features.length > 0 && (
              <div className="muted" style={{ marginTop: 4 }}>
                不可用特征：{featureBuild.unavailable_features.join(', ')}（不静默假设，补全属性后重试）
              </div>
            )}
          </div>
        )}
      </div>

      <ErrorBanner message={identificationError ?? v2Error} />

      {v2Result && (
        <>
          <div className="card">
            <div className="card-title">
              双排名结果（mode: {v2Result.mode}，Group-CV OOF permutation importance）
            </div>
            {v2Result.controllable_ranking.length > 0 && (
              <div className="section" style={{ marginBottom: 12 }}>
                <div className="card-sub">A. 可控参数重要性（Controllable）</div>
                <table className="table">
                  <thead>
                    <tr>
                      <th>排名</th>
                      <th>参数</th>
                      <th>importance</th>
                      <th>方向</th>
                    </tr>
                  </thead>
                  <tbody>
                    {v2Result.controllable_ranking.map((item) => (
                      <tr key={item.feature}>
                        <td>{item.rank}</td>
                        <td>{parameterLabel(item.feature)}</td>
                        <td className="mono">{formatNumber(item.importance, 4)}</td>
                        <td>
                          <span className={effectClass(item.effect_direction)}>
                            {effectLabel(item.effect_direction)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {v2Result.mechanism_ranking.length > 0 && (
              <div className="section">
                <div className="card-sub">B. 机理特征重要性（Mechanism Descriptor）</div>
                <table className="table">
                  <thead>
                    <tr>
                      <th>排名</th>
                      <th>机理特征</th>
                      <th>importance</th>
                      <th>方向</th>
                    </tr>
                  </thead>
                  <tbody>
                    {v2Result.mechanism_ranking.map((item) => (
                      <tr key={item.feature}>
                        <td>{item.rank}</td>
                        <td>{item.feature}</td>
                        <td className="mono">{formatNumber(item.importance, 4)}</td>
                        <td>
                          <span className={effectClass(item.effect_direction)}>
                            {effectLabel(item.effect_direction)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {Object.keys(v2Result.mechanism_group_importance).length > 0 && (
                  <div className="card-sub" style={{ marginTop: 8 }}>
                    机理组重要性：{' '}
                    {Object.entries(v2Result.mechanism_group_importance).map(([group, value]) => (
                      <StatusBadge key={group} tone="info">
                        {group}: {formatNumber(value, 3)}
                      </StatusBadge>
                    ))}
                  </div>
                )}
              </div>
            )}
            {v2Result.controllable_ranking.length === 0 &&
              v2Result.mechanism_ranking.length === 0 && (
                <EmptyState message={v2Result.claim_boundary ?? '无可用特征'} />
              )}
          </div>
        </>
      )}

      {identification && (
        <>
          <div className="card">
            <div className="card-title">
              V1 关键参数排名
              <span className="id-chip">{identification.run_id}</span>
              <span className="badge neutral">数据集 {identification.dataset_version}</span>
            </div>
            <ParameterImportanceChart results={identification.results} methods={identification.methods} />
          </div>
        </>
      )}

      {!identification && !identificationLoading && !identificationError && (
        <EmptyState message="尚未运行参数辨识。V1 展示可控参数重要性；V2 展示可控 + 机理双排名。" />
      )}

      {dataProfile && (
        <div className="card">
          <div className="card-title">当前数据状态（DataProfile）</div>
          <DataProfileCard profile={dataProfile} />
        </div>
      )}
    </div>
  )
}
