/** ECharts bar chart of parameter importance by method. Values come from the backend run. */

import ReactECharts from 'echarts-for-react'

import { parameterLabel } from '../lib/canonical'
import type { ParameterIdentificationResultItem } from '../api/types'

export function ParameterImportanceChart({
  results,
  methods,
}: {
  results: ParameterIdentificationResultItem[]
  methods: string[]
}) {
  const ordered = [...results].sort((a, b) => a.rank - b.rank)
  const parameters = ordered.map((item) => parameterLabel(item.parameter))

  const series = methods.map((method) => ({
    name: method,
    type: 'bar' as const,
    data: ordered.map((item) => item.method_importance[method] ?? 0),
  }))

  const option = {
    tooltip: { trigger: 'axis' as const },
    legend: { bottom: 0 },
    grid: { left: 40, right: 16, top: 24, bottom: 48 },
    xAxis: { type: 'category' as const, data: parameters, axisLabel: { fontSize: 11 } },
    yAxis: {
      type: 'value' as const,
      name: '归一化重要性',
      min: 0,
      max: 1,
      axisLabel: { fontSize: 11 },
    },
    series,
  }

  return <ReactECharts option={option} style={{ height: 320 }} notMerge />
}
