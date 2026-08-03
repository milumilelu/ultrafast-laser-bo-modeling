/** Build the structured context block the Agent receives for every message.
 *  Values come from the real TaskContext / PageContext stores — never invented. */

import { laserTypeLabel, materialLabel, targetLabel } from '../lib/canonical'
import type { PageName } from '../stores/pageContext'
import type { TaskContextState } from '../stores/taskContext'

export function formatTaskContextLine(context: TaskContextState | null): string {
  if (!context || !context.materialId || !context.laserType) return '未定义'
  const parts = [
    `材料=${materialLabel(context.materialId)}(${context.materialId})`,
    `激光=${laserTypeLabel(context.laserType)}`,
    `设备=${context.equipmentId ?? '未设置'}`,
    `加工=${context.geometryType ?? '未设置'}`,
    `目标=${context.targetMetrics
      .map((metric) => targetLabel(metric.target))
      .join('+')}`,
  ]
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
