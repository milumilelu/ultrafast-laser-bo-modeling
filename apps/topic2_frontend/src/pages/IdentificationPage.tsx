/** 参数辨识：Backend 执行 RSM 效应 + 置换重要性，前端只展示与解释。 */

import { useCallback, useEffect } from 'react'

import { topic2Api } from '../api/topic2'
import { ErrorBanner, EmptyState } from '../components/Banners'
import { DataProfileCard } from '../components/DataProfileCard'
import { ParameterImportanceChart } from '../components/ParameterImportanceChart'
import { StatusBadge } from '../components/StatusBadge'
import { effectClass, effectLabel, formatNumber } from '../lib/format'
import { objectiveLabel, parameterLabel, processTaskLabel } from '../lib/canonical'
import { taskContextToScope } from '../lib/scope'
import { useScopeExperiments } from '../lib/scopeData'
import { usePageContextStore } from '../stores/pageContext'
import { useScienceStore } from '../stores/science'
import { useTaskContextStore } from '../stores/taskContext'

export function IdentificationPage() {
  const context = useTaskContextStore((state) => state.context)
  const setActiveRun = usePageContextStore((state) => state.setActiveRun)
  const setQuickActions = usePageContextStore((state) => state.setQuickActions)
  const { identification, identificationLoading, identificationError, dataProfile, setIdentification } =
    useScienceStore()
  const { gates, loading } = useScopeExperiments()

  useEffect(() => {
    if (identification) {
      const top = identification.results[0]?.parameter ?? ''
      setQuickActions([
        {
          label: '让 Agent 解释结果',
          prompt: `请解释参数辨识结果（run_id=${identification.run_id}）中各项参数的重要性与作用方向。`,
        },
        { label: '为什么这个参数最重要？', prompt: `为什么 ${top} 排名第一？请基于 run_id=${identification.run_id} 的真实结果解释。` },
      ])
    } else {
      setQuickActions([])
    }
    return () => setQuickActions([])
  }, [identification, setQuickActions])

  const runIdentification = useCallback(() => {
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

  return (
    <div>
      <h1>参数辨识</h1>
      <p className="card-sub">
        基于当前 Task Context（{context.taskContextId}:v{context.version}）执行关键工艺参数辨识。
        所有 importance / effect_direction 均由 Topic2 Backend 计算。
      </p>

      <div className="row" style={{ marginBottom: 16 }}>
        <button
          className="btn primary"
          onClick={runIdentification}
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
            '运行参数辨识'
          )}
        </button>
        <StatusBadge tone="neutral">
          加工目标：{context.objective ? objectiveLabel(context.objective) : '未定义'}
        </StatusBadge>
        <StatusBadge tone="neutral">
          加工任务：{context.processType ? processTaskLabel(context.processType) : '未定义'}
        </StatusBadge>
        <StatusBadge tone={gates?.identification ? 'ok' : 'warn'}>
          当前 scope 数据：{dataProfile ? `${dataProfile.n_samples} 样本 / ${dataProfile.n_unique_designs} 设计` : '—'}
          {gates && !gates.identification && '（不足：≥4 样本 / ≥2 设计）'}
        </StatusBadge>
      </div>

      <ErrorBanner message={identificationError} />

      {identification && (
        <>
          <div className="card">
            <div className="card-title">
              关键参数排名
              <span className="id-chip">{identification.run_id}</span>
              <span className="badge neutral">数据集 {identification.dataset_version}</span>
            </div>
            <ParameterImportanceChart results={identification.results} methods={identification.methods} />
          </div>

          <div className="card">
            <div className="card-title">参数排名表</div>
            <table className="table">
              <thead>
                <tr>
                  <th>排名</th>
                  <th>参数</th>
                  <th>importance（归一化）</th>
                  <th>effect_direction</th>
                  {identification.methods.map((method) => (
                    <th key={method}>{method}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {identification.results.map((item) => (
                  <tr key={item.parameter}>
                    <td>{item.rank}</td>
                    <td>{parameterLabel(item.parameter)}</td>
                    <td className="mono">{formatNumber(item.importance, 4)}</td>
                    <td>
                      <span className={effectClass(item.effect_direction)}>
                        {effectLabel(item.effect_direction)}
                      </span>
                    </td>
                    {identification.methods.map((method) => (
                      <td className="mono" key={method}>
                        {formatNumber(item.method_importance[method] ?? 0, 4)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="card-sub" style={{ marginTop: 8 }}>
              {identification.claim_boundary}
            </div>
          </div>
        </>
      )}

      {!identification && !identificationLoading && !identificationError && (
        <EmptyState message="尚未运行参数辨识。完成后将在此展示重要性图表与排名表。" />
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
