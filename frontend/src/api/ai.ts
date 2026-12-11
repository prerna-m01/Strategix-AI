import { apiFetch, apiPost } from './client'
import type {
  CampaignRevenueModelStatus,
  DecisionQueryResponse,
  KnowledgeQueryResponse,
  RevenueEstimate,
  RevenueEstimateInput,
  SystemStatus,
} from '../types/ai'

// The AI workflow runs several read-only lookups; allow it longer than
// the default request timeout.
const AI_TIMEOUT_MS = 90_000

export const askKnowledgeBase = (question: string) =>
  apiPost<KnowledgeQueryResponse>(
    '/ai/knowledge/query',
    { question },
    AI_TIMEOUT_MS,
  )

export const askDecisionAssistant = (question: string) =>
  apiPost<DecisionQueryResponse>(
    '/ai/decision/query',
    { question },
    AI_TIMEOUT_MS,
  )

export const getCampaignRevenueModelStatus = () =>
  apiFetch<CampaignRevenueModelStatus>('/ml/campaign-revenue/status')

export const estimateCampaignRevenue = (input: RevenueEstimateInput) =>
  apiPost<RevenueEstimate>('/ml/campaign-revenue/estimate', input)

export const getSystemStatus = () =>
  apiFetch<SystemStatus>('/system/status', AI_TIMEOUT_MS)
