import { beforeEach, describe, expect, it } from 'vitest'

import { taskContextToScope, IncompleteTaskContextError } from '../scope'
import { useTaskContextStore } from '../../stores/taskContext'

function completeContext() {
  const store = useTaskContextStore.getState()
  store.update({
    materialId: 'SiC',
    laserType: 'fs',
    equipmentId: 'EQ-TEST-FS',
    geometryType: 'rectangular_groove',
    targetMetrics: [{ target: 'depth_um' }],
  })
  return useTaskContextStore.getState().context
}

describe('task context to scope', () => {
  beforeEach(() => {
    useTaskContextStore.setState({ context: useTaskContextStore.getState().reset() })
  })

  it('maps a complete task context to the backend scope', () => {
    const scope = taskContextToScope(completeContext())
    expect(scope).toEqual({
      material: 'SiC',
      laser_type: 'fs',
      equipment_id: 'EQ-TEST-FS',
      geometry_type: 'rectangular_groove',
      target: 'depth_um',
    })
  })

  it('throws when the task context is incomplete', () => {
    useTaskContextStore.getState().update({ materialId: 'SiC' })
    expect(() => taskContextToScope(useTaskContextStore.getState().context)).toThrow(
      IncompleteTaskContextError,
    )
  })
})
