/** Scientific results produced by the Topic2 Backend, kept outside components. */

import { create } from 'zustand'

import { computeDataProfile } from '../lib/dataProfile'
import type {
  DataProfile,
  Evidence,
  EvidenceCompileResult,
  ExperimentRow,
  ModelPolicyResult,
  ModelTrainingResult,
  OptimizationResult,
  ParameterIdentificationResult,
  RunSummary,
} from '../api/types'

export interface ScientificPackState {
  corpus: Record<string, unknown> | null
  knowledge: Record<string, unknown> | null
  validation: {
    validated_candidates: string[]
    rejected_candidates: string[]
    issues: { candidate_id: string; code: string; message: string; severity: string }[]
  } | null
  degraded: boolean
  llmModel: string
}

interface ScienceStore {
  identification: ParameterIdentificationResult | null
  identificationLoading: boolean
  identificationError: string | null
  modelPolicy: ModelPolicyResult | null
  modelPolicyLoading: boolean
  modelPolicyError: string | null
  training: ModelTrainingResult | null
  trainingLoading: boolean
  trainingError: string | null
  optimization: OptimizationResult | null
  optimizationLoading: boolean
  optimizationError: string | null
  evidence: EvidenceCompileResult | null
  evidenceLoading: boolean
  evidenceError: string | null
  /** RAG 检索编译出的 Topic2 Evidence[]（证据篮子，供 compile/policy/BO 使用） */
  ragEvidence: Evidence[]
  ragEvidenceMeta: {
    retrievedHits: number
    reviewedHits: number
    evidenceStatus: string
  } | null
  ragEvidenceLoading: boolean
  ragEvidenceError: string | null
  /** RAG→LLM→E2P 科学知识链（EvidenceCorpusPack → ScientificKnowledgePack → 验证） */
  scientificPack: ScientificPackState | null
  scientificLoading: boolean
  scientificError: string | null
  experiments: ExperimentRow[]
  experimentsLoading: boolean
  experimentsError: string | null
  dataProfile: DataProfile | null
  recentRuns: RunSummary[]
  recentRunsLoading: boolean
  recentRunsError: string | null
  selectedModelId: string | null
  selectionMode: 'system' | 'manual' | null
  setIdentification: (
    value: ParameterIdentificationResult | null,
    error?: string | null,
    loading?: boolean,
  ) => void
  setModelPolicy: (value: ModelPolicyResult | null, error?: string | null, loading?: boolean) => void
  setTraining: (value: ModelTrainingResult | null, error?: string | null, loading?: boolean) => void
  setOptimization: (value: OptimizationResult | null, error?: string | null, loading?: boolean) => void
  setEvidence: (value: EvidenceCompileResult | null, error?: string | null, loading?: boolean) => void
  setRagEvidence: (
    evidence: Evidence[],
    meta: { retrievedHits: number; reviewedHits: number; evidenceStatus: string } | null,
    error?: string | null,
    loading?: boolean,
  ) => void
  setScientificPack: (
    value: ScientificPackState | null,
    error?: string | null,
    loading?: boolean,
  ) => void
  setExperiments: (
    rows: ExperimentRow[],
    error?: string | null,
    loading?: boolean,
  ) => void
  setRecentRuns: (runs: RunSummary[], error?: string | null, loading?: boolean) => void
  setSelection: (modelId: string | null, mode: 'system' | 'manual') => void
  clearAll: () => void
}

const initialData = {
  identification: null,
  identificationLoading: false,
  identificationError: null,
  modelPolicy: null,
  modelPolicyLoading: false,
  modelPolicyError: null,
  training: null,
  trainingLoading: false,
  trainingError: null,
  optimization: null,
  optimizationLoading: false,
  optimizationError: null,
  evidence: null,
  evidenceLoading: false,
  evidenceError: null,
  ragEvidence: [],
  ragEvidenceMeta: null,
  ragEvidenceLoading: false,
  ragEvidenceError: null,
  scientificPack: null,
  scientificLoading: false,
  scientificError: null,
  experiments: [] as ExperimentRow[],
  experimentsLoading: false,
  experimentsError: null,
  dataProfile: null as DataProfile | null,
  recentRuns: [] as RunSummary[],
  recentRunsLoading: false,
  recentRunsError: null,
  selectedModelId: null,
  selectionMode: null as 'system' | 'manual' | null,
}

export const useScienceStore = create<ScienceStore>()((set) => ({
  ...initialData,
  setIdentification: (identification, identificationError = null, identificationLoading = false) =>
    set({ identification, identificationError, identificationLoading }),
  setModelPolicy: (modelPolicy, modelPolicyError = null, modelPolicyLoading = false) =>
    set({ modelPolicy, modelPolicyError, modelPolicyLoading }),
  setTraining: (training, trainingError = null, trainingLoading = false) =>
    set({ training, trainingError, trainingLoading }),
  setOptimization: (optimization, optimizationError = null, optimizationLoading = false) =>
    set({ optimization, optimizationError, optimizationLoading }),
  setEvidence: (evidence, evidenceError = null, evidenceLoading = false) =>
    set({ evidence, evidenceError, evidenceLoading }),
  setRagEvidence: (ragEvidence, ragEvidenceMeta, ragEvidenceError = null, ragEvidenceLoading = false) =>
    set({ ragEvidence, ragEvidenceMeta, ragEvidenceError, ragEvidenceLoading }),
  setScientificPack: (scientificPack, scientificError = null, scientificLoading = false) =>
    set({ scientificPack, scientificError, scientificLoading }),
  setExperiments: (experiments, experimentsError = null, experimentsLoading = false) => {
    const profile = computeDataProfile(experiments)
    return set({ experiments, experimentsError, experimentsLoading, dataProfile: profile })
  },
  setRecentRuns: (recentRuns, recentRunsError = null, recentRunsLoading = false) =>
    set({ recentRuns, recentRunsError, recentRunsLoading }),
  setSelection: (selectedModelId, selectionMode) => set({ selectedModelId, selectionMode }),
  clearAll: () => set({ ...initialData }),
}))
