/** DataProfile card: descriptive counts computed from backend experiment rows.
 *  Maturity judgement stays backend-side (Model Policy). */

import type { DataProfile } from '../api/types'
import { formatNumber, formatPercent } from '../lib/format'

export function DataProfileCard({ profile }: { profile: DataProfile }) {
  return (
    <div className="grid grid-3">
      <div className="stat-card">
        <div className="stat-value">{profile.n_samples}</div>
        <div className="stat-label">实验组数</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{profile.n_unique_designs}</div>
        <div className="stat-label">参数组合数</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{profile.n_features}</div>
        <div className="stat-label">工艺参数数</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{profile.batch_count}</div>
        <div className="stat-label">实验批次</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{profile.equipment_count}</div>
        <div className="stat-label">设备数</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{formatPercent(profile.missing_rate)}</div>
        <div className="stat-label">数据缺失率</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{formatPercent(profile.replicate_ratio)}</div>
        <div className="stat-label">重复实验占比</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">{profile.coverage_score === null ? '—' : formatNumber(profile.coverage_score)}</div>
        <div className="stat-label">参数覆盖度</div>
      </div>
      <div className="stat-card">
        <div className="stat-value">后端判定</div>
        <div className="stat-label">数据成熟度由模型策略判定</div>
      </div>
    </div>
  )
}
