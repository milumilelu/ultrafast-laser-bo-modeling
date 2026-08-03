import { beforeEach, describe, expect, it } from 'vitest'

import { taskContextToScope, IncompleteTaskContextError } from '../scope'
import { useTaskContextStore } from '../../stores/taskContext'

function completeContext() {
  const store = useTaskContextStore.getState()
  store.update({
    materialId: 'SiC',
    laserType: 'fs',
    equipmentId: 'EQ-TEST-FS',
    processType: 'rectangular_groove',
    objective: 'efficiency_first',
  })
  return useTaskContextStore.getState().context
}

describe('task context to scope', () => {
  beforeEach(() => {
    useTaskContextStore.setState({ context: useTaskContextStore.getState().reset() })
  })

  it('maps efficiency-first to depth maximization scope', () => {
    const scope = taskContextToScope(completeContext())
    expect(scope).toEqual({
      material: 'SiC',
      laser_type: 'fs',
      equipment_id: 'EQ-TEST-FS',
      geometry_type: 'rectangular_groove',
      target: 'depth_um',
    })
  })

  it('maps quality-first to roughness minimization scope', () => {
    completeContext()
    useTaskContextStore.getState().update({ objective: 'quality_first' })
    const scope = taskContextToScope(useTaskContextStore.getState().context)
    expect(scope.target).toBe('roughness_um')
  })

  it('maps custom process type to custom geometry canonical id', () => {
    completeContext()
    useTaskContextStore.getState().update({ processType: 'custom' })
    const scope = taskContextToScope(useTaskContextStore.getState().context)
    expect(scope.geometry_type).toBe('custom')
  })

  it('throws when the task context is incomplete', () => {
    useTaskContextStore.getState().update({ materialId: 'SiC' })
    expect(() => taskContextToScope(useTaskContextStore.getState().context)).toThrow(
      IncompleteTaskContextError,
    )
  })
})
