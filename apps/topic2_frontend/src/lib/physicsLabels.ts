/** 物理特征 / 机理组 / 科学候选类型 / 语义角色的用户友好中文标签。 */

export const PHYSICS_FEATURE_LABELS: Record<string, string> = {
  pulse_energy: '单脉冲能量',
  pulse_interval: '脉冲间隔',
  pulse_spacing: '脉冲间距',
  line_energy: '线能量',
  areal_energy: '面能量密度',
  peak_fluence: '峰值通量',
  peak_power: '峰值功率',
  peak_intensity: '峰值强度',
  pulse_overlap: '脉冲重叠率',
  hatch_overlap: '填充重叠率',
  pulses_per_spot: '单点脉冲数',
  normalized_fluence: '归一化通量',
  thermal_accumulation_number: '热积累系数',
}

export const MECHANISM_GROUP_LABELS: Record<string, string> = {
  energy_delivery: '能量输送组',
  overlap: '光斑重叠组',
  thermal: '热效应组',
}

export const CANDIDATE_TYPE_LABELS: Record<string, string> = {
  parameter_value: '参数数值',
  parameter_range: '参数范围',
  parameter_effect: '参数效应',
  relative_importance: '相对重要性',
  interaction: '参数交互',
  functional_shape: '函数关系',
  material_property: '材料属性',
  optical_property: '光学属性',
  threshold: '加工阈值',
  formula: '公式',
  mechanism: '机理',
  reported_optimum: '报道最优值',
  experimental_condition: '实验条件',
  historical_pattern: '历史规律',
  historical_model: '历史模型',
}

export const SEMANTIC_ROLE_LABELS: Record<string, string> = {
  experimental_condition: '实验条件',
  scanned_range: '扫描范围',
  reported_optimum: '报道最优值',
  observed_relation: '观测关系',
  reported_result: '报道结果',
  control_value: '对照值',
  property_constant: '材料常数',
  assumption: '假设',
}

export function physicsFeatureLabel(name: string): string {
  return PHYSICS_FEATURE_LABELS[name] ?? name
}

export function mechanismGroupLabel(name: string): string {
  return MECHANISM_GROUP_LABELS[name] ?? name
}

export function candidateTypeLabel(type: string): string {
  return CANDIDATE_TYPE_LABELS[type] ?? type
}

export function semanticRoleLabel(role: string | null | undefined): string {
  if (!role) return '—'
  return SEMANTIC_ROLE_LABELS[role] ?? role
}
