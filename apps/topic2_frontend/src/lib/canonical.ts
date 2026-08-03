/** Canonical ID helpers and display labels: the system never uses free text as a formal entity identifier. */

import type { LaserType, TargetName } from '../api/types'

export interface LabeledOption {
  value: string
  label: string
}

export const MATERIAL_LABELS: Record<string, string> = {
  AlSiC: '铝碳化硅 AlSiC',
  CFRP: '碳纤维复合材料 CFRP',
  Diamond: '金刚石 Diamond',
  FusedSilica: '熔融石英 FusedSilica',
  SiC: '碳化硅 SiC',
  Ti6Al4V: '钛合金 Ti6Al4V',
  ZrO2: '氧化锆 ZrO2',
}

export const LASER_LABELS: Record<LaserType, string> = {
  fs: '飞秒 (fs)',
  ps: '皮秒 (ps)',
}

export const TARGET_LABELS: Record<TargetName, string> = {
  depth_um: '深度 depth_um',
  roughness_um: '表面粗糙度 roughness_um',
}

export const GEOMETRY_LABELS: Record<string, string> = {
  rectangular_groove: '矩形沟槽',
  flat_milling: '平面铣削',
  pocket: '腔体加工',
  cutting: '切割',
}

export const PARAMETER_LABELS: Record<string, string> = {
  pulse_width_ps: '脉宽 (ps)',
  frequency_kHz: '频率 (kHz)',
  hatch_spacing_um: '填充间距 (μm)',
  passes: '加工遍数',
  scan_speed_mm_s: '扫描速度 (mm/s)',
}

/** Backend values are already canonical ids; these maps only add display labels. */
export function materialLabel(id: string): string {
  return MATERIAL_LABELS[id] ?? id
}

export function laserTypeLabel(type: LaserType): string {
  return LASER_LABELS[type] ?? type
}

export function geometryLabel(id: string): string {
  return GEOMETRY_LABELS[id] ?? id
}

export function targetLabel(target: TargetName): string {
  return TARGET_LABELS[target] ?? target
}

export function parameterLabel(name: string): string {
  return PARAMETER_LABELS[name] ?? name
}

/** A formal identifier must match the canonical pattern and resolve to a known entity. */
export function isCanonicalId(kind: string, value: string | null | undefined): boolean {
  if (value === null || value === undefined || value.trim() === '') return false
  if (kind === 'material') return Object.prototype.hasOwnProperty.call(MATERIAL_LABELS, value)
  if (kind === 'laser_type') return value === 'fs' || value === 'ps'
  if (kind === 'target') return value === 'depth_um' || value === 'roughness_um'
  return /^[A-Za-z0-9_-]+$/.test(value)
}

/** Direction derived from the backend BO convention: depth is maximized, roughness minimized. */
export function targetDirection(target: TargetName): 'maximize' | 'minimize' {
  return target === 'depth_um' ? 'maximize' : 'minimize'
}

export function formatTargetGoal(target: TargetName): string {
  return target === 'depth_um' ? '深度最大化' : '粗糙度最小化'
}
