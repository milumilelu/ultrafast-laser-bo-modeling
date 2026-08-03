/** Map the global TaskContext to the backend TaskScope. The scope is the only
 *  official scientific request shape; free-text fields never leak into it. */

import type { TaskScope } from '../api/types'
import type { TaskContextState } from '../stores/taskContext'

export class IncompleteTaskContextError extends Error {
  constructor(missing: string[]) {
    super(`Task Context 不完整，缺少：${missing.join('、')}`)
    this.name = 'IncompleteTaskContextError'
  }
}

export function taskContextToScope(context: TaskContextState): TaskScope {
  const missing: string[] = []
  if (!context.materialId) missing.push('材料')
  if (!context.laserType) missing.push('激光类型')
  if (!context.equipmentId) missing.push('设备')
  if (!context.geometryType) missing.push('加工几何')
  if (context.targetMetrics.length === 0) missing.push('目标指标')
  if (missing.length > 0) throw new IncompleteTaskContextError(missing)
  return {
    material: context.materialId as string,
    laser_type: context.laserType as TaskScope['laser_type'],
    equipment_id: context.equipmentId as string,
    geometry_type: context.geometryType as string,
    target: context.targetMetrics[0].target,
  }
}
