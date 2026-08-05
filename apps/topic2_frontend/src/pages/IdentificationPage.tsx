/** 参数辨识 V2：raw / physics / hybrid 三模式 + 双排名输出。
 *  设备光学/材料属性从工艺任务页（TaskPage）设置后自动读取；
 *  物理特征由公式引擎构建（缺属性时如实显示 unavailable 与原因，不静默假设）。 */

import { useCallback, useEffect, useState } from 'react'

import { agentApi } from '../api/agent'
import { ErrorBanner, EmptyState } from '../components/Banners'
import { DataProfileCard } from '../components/DataProfileCard'
import { StatusBadge } from '../components/StatusBadge'
import { effectClass, effectLabel, formatNumber } from '../lib/format'
import { objectiveLabel, parameterLabel } from '../lib/canonical'
import { mechanismGroupLabel, physicsFeatureLabel } from '../lib/physicsLabels'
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
  const setQuickActions = usePageContextStore((state) => state.setQuickActions)
  const { dataProfile } = useScienceStore()
  const scientificPack = useScienceStore((state) => state.scientificPack)
  const { gates, loading, experiments } = useScopeExperiments()

  const [mode, setMode] = useState<Mode>('raw')
  const [v2Result, setV2Result] = useState<V2Result | null>(null)
  const [v2Loading, setV2Loading] = useState(false)
  const [v2Error, setV2Error] = useState<string | null>(null)

  const deviceProperties = context.deviceProperties
  const spotComplete =
    Boolean(deviceProperties.spotRadiusUm) && Boolean(deviceProperties.spotDefinition)

  useEffect(() => {
    const top = v2Result?.controllable_ranking?.[0]?.feature ?? ''
    if (top || v2Result) {
      setQuickActions([
        {
          label: '让 Agent 解释结果',
          prompt: `请解释参数辨识结果（mode=${v2Result?.mode ?? 'raw'}）中可控参数与机理特征的重要性与作用方向。`,
        },
        { label: '为什么这个参数最重要？', prompt: `为什么 ${top} 排名第一？请基于真实结果解释。` },
      ])
    } else {
      setQuickActions([])
    }
    return () => setQuickActions([])
  }, [v2Result, setQuickActions])

  const runIdentificationV2 = useCallback(() => {
    let scope
    try {
      scope = taskContextToScope(context)
    } catch (error) {
      setV2Error(error instanceof Error ? error.message : '任务不完整')
      return
    }
    const rows = experiments.map((row) => ({ ...row }) as unknown as Record<string, unknown>)
    const devicePropertiesPayload: Record<string, { value: number; unit: string }> = {}
    // 任务页手动设置优先；缺失项从共享科学知识（阈值/材料属性候选）自动推导
    if (spotComplete) {
      devicePropertiesPayload.spot_radius_um = {
        value: Number(deviceProperties.spotRadiusUm),
        unit: 'um',
      }
    }
    if (deviceProperties.thermalDiffusivityM2S.trim()) {
      devicePropertiesPayload.thermal_diffusivity_m2_s = {
        value: Number(deviceProperties.thermalDiffusivityM2S),
        unit: 'm2/s',
      }
    }
    if (deviceProperties.ablationThresholdJcm2.trim()) {
      devicePropertiesPayload.ablation_threshold_J_m2 = {
        value: Number(deviceProperties.ablationThresholdJcm2),
        unit: 'J/cm2',
      }
    }
    // 知识包自动推导（仅填补缺失）
    const knowledgeCandidates = (
      (scientificPack?.knowledge?.candidates as unknown[] | undefined) ?? []
    ) as { type?: string; property?: string | null; value?: number | null; unit?: string | null }[]
    for (const candidate of knowledgeCandidates) {
      if (candidate.value == null || !candidate.unit) continue
      if (
        candidate.type === 'threshold' &&
        candidate.property === 'ablation_threshold' &&
        !devicePropertiesPayload.ablation_threshold_J_m2
      ) {
        devicePropertiesPayload.ablation_threshold_J_m2 = {
          value: candidate.value,
          unit: candidate.unit,
        }
      }
      if (
        candidate.type === 'material_property' &&
        candidate.property === 'thermal_diffusivity' &&
        !devicePropertiesPayload.thermal_diffusivity_m2_s
      ) {
        devicePropertiesPayload.thermal_diffusivity_m2_s = {
          value: candidate.value,
          unit: candidate.unit,
        }
      }
    }
    setV2Loading(true)
    setV2Error(null)
    agentApi
      .runIdentificationV2({
        rows,
        target: scope.target,
        mode,
        device_properties: devicePropertiesPayload,
      })
      .then((result) => setV2Result(result as unknown as V2Result))
      .catch((error) =>
        setV2Error(error instanceof Error ? error.message : '参数辨识 V2 失败'),
      )
      .finally(() => setV2Loading(false))
  }, [context, experiments, mode, deviceProperties, spotComplete, scientificPack])

  const featureBuild = v2Result?.feature_build

  return (
    <div>
      <h1>参数辨识</h1>
      <p className="card-sub">
        基于当前任务（{context.taskContextId}:v{context.version}）。可选三种分析视角：仅看
        可调工艺旋钮、仅看物理作用过程、或两者结合；辨识结果区分「可控参数」与
        「物理机理特征」两组排名。设备/材料属性来自工艺任务页设置或共享科学知识。
      </p>

      <div className="row" style={{ marginBottom: 16 }}>
        <StatusBadge tone="neutral">
          加工目标：{context.objective ? objectiveLabel(context.objective) : '未定义'}
        </StatusBadge>
        <StatusBadge tone={gates?.identification ? 'ok' : 'warn'}>
          当前数据：{dataProfile ? `${dataProfile.n_samples} 组实验 / ${dataProfile.n_unique_designs} 种参数组合` : '—'}
        </StatusBadge>
      </div>

      <div className="card">
        <div className="card-title">参数辨识：分析视角与物理特征</div>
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
              {value === 'raw'
                ? '工艺旋钮视角（只看可直接设置的参数）'
                : value === 'physics'
                  ? '物理过程视角（只看机理特征）'
                  : '综合视角（两者结合）'}
            </label>
          ))}
        </div>

        {mode !== 'raw' && (
          <div style={{ marginBottom: 12, fontSize: 13 }}>
            <StatusBadge tone={spotComplete ? 'ok' : 'warn'}>
              光斑半径：{deviceProperties.spotRadiusUm || '未设置'} μm（
              {deviceProperties.spotDefinition === '1/e2'
                ? '1/e² 定义'
                : deviceProperties.spotDefinition === 'fwhm'
                  ? 'FWHM 定义'
                  : '未定义'}
              ）
            </StatusBadge>{' '}
            <StatusBadge tone={deviceProperties.thermalDiffusivityM2S ? 'ok' : 'warn'}>
              热扩散系数：{deviceProperties.thermalDiffusivityM2S || '未设置'}
            </StatusBadge>{' '}
            <StatusBadge tone={deviceProperties.ablationThresholdJcm2 ? 'ok' : 'warn'}>
              烧蚀阈值：{deviceProperties.ablationThresholdJcm2 || '未设置'} J/cm²
            </StatusBadge>
            {!spotComplete && (
              <div className="muted" style={{ marginTop: 4 }}>
                光斑半径与其定义未成对设置 —— 依赖光斑的物理特征（峰值通量、归一化通量、
                脉冲重叠率等）将无法计算，可在工艺任务页补全。
              </div>
            )}
          </div>
        )}

        <button
          className="btn primary"
          onClick={runIdentificationV2}
          disabled={v2Loading || loading || !gates?.identification}
          title="分析各参数对加工结果的影响程度；缺少设备属性时如实标注无法计算的物理特征"
        >
          {v2Loading ? (
            <>
              <span className="spinner" /> 特征构建 + 分析中…
            </>
          ) : (
            '运行参数辨识'
          )}
        </button>
        {featureBuild && (
          <div style={{ marginTop: 8, fontSize: 13 }}>
            <StatusBadge tone={featureBuild.available_features.length > 0 ? 'ok' : 'warn'}>
              物理特征可用：{featureBuild.available_features.length} 项
            </StatusBadge>{' '}
            {featureBuild.missing_device_properties.length > 0 && (
              <StatusBadge tone="warn">
                缺少设备属性：{featureBuild.missing_device_properties
                  .map((name) =>
                    name === 'spot_radius_um'
                      ? '光斑半径'
                      : name === 'thermal_diffusivity_m2_s'
                        ? '热扩散系数'
                        : name === 'ablation_threshold_J_m2'
                          ? '烧蚀阈值'
                          : name,
                  )
                  .join('、')}
              </StatusBadge>
            )}
            {featureBuild.unavailable_features.length > 0 && (
              <div className="muted" style={{ marginTop: 4 }}>
                无法计算的物理特征：{featureBuild.unavailable_features
                  .map(physicsFeatureLabel)
                  .join('、')}
                （不猜测缺项，补全属性后重试）
              </div>
            )}
          </div>
        )}
      </div>

      <ErrorBanner message={v2Error} />

      {v2Result && (
        <div className="card">
          <div className="card-title">
            辨识结果（{v2Result.mode === 'raw' ? '工艺旋钮视角' : v2Result.mode === 'physics' ? '物理过程视角' : '综合视角'}，交叉验证置换重要性）
          </div>
          {v2Result.controllable_ranking.length > 0 && (
            <div className="section" style={{ marginBottom: 12 }}>
              <div className="card-sub">A. 工艺旋钮影响排名（可直接设置的参数）</div>
              <table className="table">
                <thead>
                  <tr>
                    <th>排名</th>
                    <th>参数</th>
                    <th>影响程度</th>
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
              <div className="card-sub">B. 物理机理特征影响排名（反映物理作用过程）</div>
              <table className="table">
                <thead>
                  <tr>
                    <th>排名</th>
                    <th>物理机理特征</th>
                    <th>影响程度</th>
                    <th>方向</th>
                  </tr>
                </thead>
                <tbody>
                  {v2Result.mechanism_ranking.map((item) => (
                    <tr key={item.feature}>
                      <td>{item.rank}</td>
                      <td>{physicsFeatureLabel(item.feature)}</td>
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
                  机理类别影响：{' '}
                  {Object.entries(v2Result.mechanism_group_importance).map(([group, value]) => (
                    <StatusBadge key={group} tone="info">
                      {mechanismGroupLabel(group)}：{formatNumber(value, 3)}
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
      )}

      {!v2Result && !v2Loading && !v2Error && (
        <EmptyState message="尚未运行参数辨识。完成后将在此展示工艺旋钮与物理机理两组影响排名。" />
      )}

      {dataProfile && (
        <div className="card">
          <div className="card-title">当前数据概况</div>
          <DataProfileCard profile={dataProfile} />
        </div>
      )}
    </div>
  )
}
