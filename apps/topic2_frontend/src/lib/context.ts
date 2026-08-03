/** Build the structured context block the Agent receives for every message.
 *  Values come from the real TaskContext / PageContext stores — never invented. */

import {
  laserTypeLabel,
  materialLabel,
  objectiveLabel,
  processParamLabel,
  processTaskLabel,
  targetLabel,
} from '../lib/canonical'
import type { PageName } from '../stores/pageContext'
import type { TaskContextState } from '../stores/taskContext'

export function formatTaskContextLine(context: TaskContextState | null): string {
  if (!context || !context.materialId || !context.laserType) return '未定义'
  const parts = [
    `材料=${materialLabel(context.materialId)}(${context.materialId})`,
    `激光=${laserTypeLabel(context.laserType)}`,
    `设备=${context.equipmentId ?? '未设置'}`,
    `加工任务=${context.processType ? processTaskLabel(context.processType) : '未设置'}`,
    `加工目标=${context.objective ? objectiveLabel(context.objective) : '未设置'}`,
  ]
  const params = Object.entries(context.processParams)
    .filter(([, value]) => value !== '' && value !== null && value !== undefined)
    .map(([key, value]) => `${processParamLabel(key) ?? key}=${String(value)}`)
  if (params.length > 0) parts.push(`任务参数=${params.join(',')}`)
  const targets = context.targetMetrics.map((metric) => targetLabel(metric.target))
  if (targets.length > 0) parts.push(`科学目标=${targets.join('+')}`)
  return parts.join(' / ')
}

export function buildAgentSystemPrefix(
  task: TaskContextState | null,
  page: PageName,
  activeRunId: string | null | undefined,
  activeModelId: string | null | undefined,
): string {
  const lines = [
    `[TaskContext ${task?.taskContextId ?? 'none'} v${task?.version ?? '-'}] ${formatTaskContextLine(task)}`,
    `[PageContext] page=${page}${activeRunId ? ` active_run_id=${activeRunId}` : ''}${activeModelId ? ` active_model_id=${activeModelId}` : ''}`,
    `[Rule] 解释必须以实际后端运行结果与检索证据为依据，不得虚构科学指标。`,
  ]
  return lines.join('\n')
}
