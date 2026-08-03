import { describe, expect, it, vi } from 'vitest'

import { topic2Api } from '../topic2'

const base = '/api/v1'

describe('topic2 api adapter', () => {
  it('builds experiment query with filters', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ items: [] }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await topic2Api.experiments({ material: 'SiC', laser_type: 'fs' })

    const [url] = fetchMock.mock.calls[0]
    expect(url).toContain(`${base}/experiments`)
    expect(url).toContain('material=SiC')
    expect(url).toContain('laser_type=fs')

    vi.unstubAllGlobals()
  })

  it('omits empty filters from the query string', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ items: [] }),
    })
    vi.stubGlobal('fetch', fetchMock)

    await topic2Api.experiments({ material: null, target: undefined })

    const [url] = fetchMock.mock.calls[0]
    expect(url).not.toContain('material=')
    expect(url).not.toContain('target=')

    vi.unstubAllGlobals()
  })

  it('surfaces backend errors with detail', async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 422,
      text: async () => 'no comparable experiments found',
    })
    vi.stubGlobal('fetch', fetchMock)

    await expect(
      topic2Api.runParameterIdentification({
        material: 'SiC',
        laser_type: 'fs',
        equipment_id: 'EQ-TEST-FS',
        geometry_type: 'rectangular_groove',
        target: 'depth_um',
      }),
    ).rejects.toThrow(/no comparable experiments found/)

    vi.unstubAllGlobals()
  })
})
