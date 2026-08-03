/** Global Task Context store with canonical IDs and mandatory version bumps.
 *  Every formal modification increments version; the Agent always binds to id + version. */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'

import type { LaserType, TargetName } from '../api/types'

export interface TargetMetric {
  target: TargetName
}

export interface TaskContextState {
  taskContextId: string
  version: number
  materialId: string | null
  materialGrade: string | null
  laserType: LaserType | null
  equipmentId: string | null
  processType: string | null
  geometryType: string | null
  targetMetrics: TargetMetric[]
  datasetId: string | null
  selectedModelId: string | null
  createdAt: string
  updatedAt: string
}

export interface TaskContextPatch {
  materialId?: string | null
  materialGrade?: string | null
  laserType?: LaserType | null
  equipmentId?: string | null
  processType?: string | null
  geometryType?: string | null
  targetMetrics?: TargetMetric[]
  datasetId?: string | null
  selectedModelId?: string | null
}

let taskSequence = 0
let lastTaskId = ''

function nextTaskId(): string {
  if (lastTaskId) {
    const match = /^TASK-(\d+)$/.exec(lastTaskId)
    if (match) {
      taskSequence = Number(match[1])
      lastTaskId = ''
    }
  }
  taskSequence += 1
  return `TASK-${String(taskSequence).padStart(4, '0')}`
}

function createInitialContext(): TaskContextState {
  const now = new Date().toISOString()
  const initial: TaskContextState = {
    taskContextId: nextTaskId(),
    version: 1,
    materialId: null,
    materialGrade: null,
    laserType: null,
    equipmentId: null,
    processType: null,
    geometryType: null,
    targetMetrics: [],
    datasetId: null,
    selectedModelId: null,
    createdAt: now,
    updatedAt: now,
  }
  lastTaskId = initial.taskContextId
  return initial
}

interface TaskContextStore {
  context: TaskContextState
  update: (patch: TaskContextPatch) => TaskContextState
  reset: () => TaskContextState
  isComplete: (context?: TaskContextState) => boolean
}

export const useTaskContextStore = create<TaskContextStore>()(
  persist(
    (set, get) => ({
      context: createInitialContext(),
      update: (patch) => {
        const current = get().context
        const next: TaskContextState = {
          ...current,
          ...patch,
          version: current.version + 1,
          updatedAt: new Date().toISOString(),
        }
        set({ context: next })
        return next
      },
      reset: () => {
        const next = createInitialContext()
        set({ context: next })
        return next
      },
      isComplete: (context) => {
        const target = context ?? get().context
        return (
          target.materialId !== null &&
          target.laserType !== null &&
          target.equipmentId !== null &&
          target.geometryType !== null &&
          target.geometryType !== '' &&
          target.targetMetrics.length > 0
        )
      },
    }),
    {
      name: 'topic2-task-context',
      onRehydrateStorage: () => (state) => {
        if (state && state.context) {
          lastTaskId = state.context.taskContextId
        }
      },
    },
  ),
)
