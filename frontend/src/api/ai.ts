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

export const askKnowledgeBase = (token: string, question: string) =>
  apiPost<KnowledgeQueryResponse>(
    '/ai/knowledge/query',
    { question },
    token,
    AI_TIMEOUT_MS,
  )

export const askDecisionAssistant = (token: string, question: string) =>
  apiPost<DecisionQueryResponse>(
    '/ai/decision/query',
    { question },
    token,
    AI_TIMEOUT_MS,
  )

export const getCampaignRevenueModelStatus = (token: string) =>
  apiFetch<CampaignRevenueModelStatus>('/ml/campaign-revenue/status', token)

export const estimateCampaignRevenue = (token: string, input: RevenueEstimateInput) =>
  apiPost<RevenueEstimate>('/ml/campaign-revenue/estimate', input, token)

export const getSystemStatus = (token: string) =>
  apiFetch<SystemStatus>('/system/status', token, AI_TIMEOUT_MS)
