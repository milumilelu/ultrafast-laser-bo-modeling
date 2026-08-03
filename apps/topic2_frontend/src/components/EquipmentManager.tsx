/** 设备管理：选择设备型号 → 展示设备参数；支持通过 Agent 服务新建设备档案。 */

import { useCallback, useEffect, useState } from 'react'

import { agentApi } from '../api/agent'
import type { EquipmentProfile, EquipmentProfileBase } from '../api/types'
import { topic2Api } from '../api/topic2'
import { equipmentParamLabel, formatNumberValue } from '../lib/equipmentFormat'
import { useAgentStore } from '../stores/agent'
import { NewEquipmentModal } from './NewEquipmentModal'

export interface EquipmentOption {
  id: string
  name: string
  source: 'agent' | 'topic2'
  active?: boolean
}

export function EquipmentManager({
  selectedId,
  onSelect,
}: {
  selectedId: string | null
  onSelect: (id: string) => void
}) {
  const degraded = useAgentStore((state) => state.degraded)
  const [agentProfiles, setAgentProfiles] = useState<EquipmentProfileBase[]>([])
  const [topic2Equipment, setTopic2Equipment] = useState<{ equipment_id: string; laser_id: string | null; machine_id: string | null }[]>([])
  const [detail, setDetail] = useState<EquipmentProfile | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [showNew, setShowNew] = useState(false)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      if (!degraded) {
        const profiles = await agentApi.listEquipmentProfiles()
        setAgentProfiles(profiles)
      }
    } catch (err) {
      setError(err instanceof Error ? `设备档案读取失败：${err.message}` : '设备档案读取失败')
    }
    try {
      const result = await topic2Api.equipment()
      setTopic2Equipment(result.items)
    } catch (err) {
      setError(err instanceof Error ? `Topic2 设备读取失败：${err.message}` : 'Topic2 设备读取失败')
    }
    setLoading(false)
  }, [degraded])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const options: EquipmentOption[] = [
    ...agentProfiles.map((profile) => ({
      id: profile.equipment_profile_id,
      name: `${profile.profile_name ?? profile.equipment_profile_id}${profile.is_active ? '（当前激活）' : ''}`,
      source: 'agent' as const,
      active: profile.is_active === 1,
    })),
    ...topic2Equipment.map((item) => ({
      id: item.equipment_id,
      name: `${item.equipment_id}（${item.laser_id ?? '—'}）`,
      source: 'topic2' as const,
    })),
  ]

  useEffect(() => {
    if (!selectedId) return
    const option = options.find((item) => item.id === selectedId)
    if (!option) return
    if (option.source === 'agent') {
      agentApi
        .getEquipmentProfile(selectedId)
        .then(setDetail)
        .catch((err) => setError(err instanceof Error ? err.message : '读取设备参数失败'))
    } else {
      setDetail(null)
    }
  }, [selectedId, options.length]) // eslint-disable-line react-hooks/exhaustive-deps

  const sectionRows = (section: Record<string, number | string | null> | undefined) => {
    if (!section) return []
    return Object.entries(section).filter(([, value]) => value !== null && value !== '')
  }

  return (
    <div>
      <div className="row" style={{ marginBottom: 12 }}>
        <div className="field" style={{ flex: 1, marginBottom: 0 }}>
          <label>设备型号</label>
          <select
            value={selectedId ?? ''}
            onChange={(event) => onSelect(event.target.value)}
          >
            <option value="">— 选择设备 —</option>
            {options.map((option) => (
              <option key={`${option.source}-${option.id}`} value={option.id}>
                [{option.source === 'agent' ? '设备档案' : 'Topic2'}] {option.name}
              </option>
            ))}
          </select>
        </div>
        <div style={{ display: 'flex', alignItems: 'flex-end', gap: 8 }}>
          <button className="btn" onClick={() => void refresh()} disabled={loading}>
            刷新
          </button>
          {!degraded && (
            <button className="btn primary" onClick={() => setShowNew(true)}>
              + 新建设备
            </button>
          )}
        </div>
      </div>

      {degraded && (
        <div className="warn-banner" style={{ margin: 0, marginBottom: 12 }}>
          Agent 服务不可用，新建设备与设备档案不可用；仅显示 Topic2 数据库中已有设备（有实验数据）。
        </div>
      )}
      {error && (
        <div className="error-banner" style={{ margin: 0, marginBottom: 12 }}>
          {error}
        </div>
      )}

      {selectedId && (
        <div className="card" style={{ background: 'var(--bg)' }}>
          <div className="card-title">设备参数（{selectedId}）</div>
          {detail ? (
            <div className="grid grid-3">
              {[
                ['激光光源', detail.laser_source],
                ['光学系统', detail.optical_setup],
                ['运动系统', detail.motion_system],
                ['工艺能力', detail.process_capability],
              ].map(([title, section]) => {
                const rows = sectionRows(section as Record<string, number | string | null>)
                if (rows.length === 0) return null
                return (
                  <div key={String(title)}>
                    <h3 style={{ fontSize: 13, marginBottom: 4 }}>{String(title)}</h3>
                    <table className="table">
                      <tbody>
                        {rows.map(([key, value]) => (
                          <tr key={key}>
                            <td style={{ color: 'var(--text-secondary)' }}>{equipmentParamLabel(key)}</td>
                            <td className="mono">{formatNumberValue(value)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )
              })}
            </div>
          ) : (
            <div className="card-sub" style={{ marginBottom: 0 }}>
              Topic2 数据库设备记录：equipment_id / laser_id / machine_id。如需完整设备参数（波长、功率、频率范围等），请从「设备档案」中选择。
            </div>
          )}
        </div>
      )}

      {showNew && (
        <NewEquipmentModal
          onClose={() => setShowNew(false)}
          onCreated={async (id) => {
            setShowNew(false)
            await refresh()
            onSelect(id)
          }}
        />
      )}
    </div>
  )
}
