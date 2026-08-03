import { beforeEach, describe, expect, it } from 'vitest'

import { useTaskContextStore } from '../taskContext'

describe('task context store', () => {
  beforeEach(() => {
    useTaskContextStore.setState({ context: useTaskContextStore.getState().reset() })
  })

  it('starts with a unique id and version 1', () => {
    const first = useTaskContextStore.getState().context
    const second = useTaskContextStore.getState().reset()
    expect(first.taskContextId).toMatch(/^TASK-\d{4}$/)
    expect(first.version).toBe(1)
    expect(second.taskContextId).not.toBe(first.taskContextId)
  })

  it('increments version on every formal update', () => {
    const store = useTaskContextStore.getState()
    const v1 = store.context.version
    store.update({ materialId: 'SiC' })
    expect(useTaskContextStore.getState().context.version).toBe(v1 + 1)
    const v2 = useTaskContextStore.getState().context.version
    useTaskContextStore.getState().update({ targetMetrics: [{ target: 'depth_um' }] })
    expect(useTaskContextStore.getState().context.version).toBe(v2 + 1)
  })

  it('persists updated fields and timestamps', () => {
    const store = useTaskContextStore.getState()
    store.update({
      materialId: 'SiC',
      laserType: 'fs',
      equipmentId: 'EQ-TEST-FS',
      geometryType: 'rectangular_groove',
      targetMetrics: [{ target: 'depth_um' }],
    })
    const context = useTaskContextStore.getState().context
    expect(context.materialId).toBe('SiC')
    expect(context.targetMetrics[0].target).toBe('depth_um')
    expect(context.updatedAt >= context.createdAt).toBe(true)
  })

  it('isComplete reflects a fully defined task', () => {
    const store = useTaskContextStore.getState()
    expect(store.isComplete()).toBe(false)
    store.update({
      materialId: 'SiC',
      laserType: 'fs',
      equipmentId: 'EQ-TEST-FS',
      geometryType: 'rectangular_groove',
      targetMetrics: [{ target: 'depth_um' }],
    })
    expect(useTaskContextStore.getState().isComplete()).toBe(true)
  })
})
