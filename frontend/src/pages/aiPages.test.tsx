import { fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../context/AuthContext'
import { ME, mockApi } from '../test/mockApi'
import { DecisionPage } from './DecisionPage'
import { KnowledgePage } from './KnowledgePage'
import { PredictionPage } from './PredictionPage'

function renderPage(page: ReactNode) {
  return render(<AuthProvider>{page}</AuthProvider>)
}

function ask(question: string) {
  fireEvent.change(screen.getByRole('textbox'), {
    target: { value: question },
  })
  fireEvent.click(screen.getByRole('button', { name: 'Ask' }))
}

const CITATION = {
  source_path: 'README.md',
  title: 'README.md',
  chunk_index: 0,
  score: 0.42,
  excerpt: 'Strategix AI is an enterprise-focused AI platform.',
}

const KNOWLEDGE_BASE_SIZE = {
  generator: 'extractive',
  indexed_document_count: 6,
  indexed_chunk_count: 40,
}

describe('AI pages', () => {
  beforeEach(() => {
    localStorage.setItem('strategix_ai_token', 'test-token')
  })

  afterEach(() => {
    localStorage.clear()
    vi.unstubAllGlobals()
  })

  it('knowledge assistant shows retrieved passages with their sources', async () => {
    mockApi({
      '/auth/me': ME,
      '/ai/knowledge/query': {
        status: 'answered',
        question: 'What is Strategix AI?',
        answer: `[README.md] ${CITATION.excerpt}`,
        citations: [CITATION],
        retrieved_chunk_count: 1,
        message: 'Answer grounded in 1 source chunk(s).',
        ...KNOWLEDGE_BASE_SIZE,
      },
    })
    renderPage(<KnowledgePage />)

    ask('What is Strategix AI?')

    // Once as the best-matching answer line, once as the source passage.
    expect(await screen.findAllByText(CITATION.excerpt)).toHaveLength(2)
    expect(
      screen.getByRole('list', { name: 'Best-matching lines' }),
    ).toBeInTheDocument()
    expect(screen.getByText('Extractive · no LLM')).toBeInTheDocument()
    expect(screen.getAllByText('README.md').length).toBeGreaterThan(0)
  })

  it('knowledge assistant reports no relevant context instead of an answer', async () => {
    mockApi({
      '/auth/me': ME,
      '/ai/knowledge/query': {
        status: 'no_context',
        question: 'moons of Jupiter',
        answer: null,
        citations: [],
        retrieved_chunk_count: 0,
        message: 'No relevant context was found for this query.',
        ...KNOWLEDGE_BASE_SIZE,
      },
    })
    renderPage(<KnowledgePage />)

    ask('moons of Jupiter')

    expect(
      await screen.findByText('No relevant documentation found'),
    ).toBeInTheDocument()
    expect(screen.queryByText('Retrieved answer')).not.toBeInTheDocument()
  })

  it('knowledge assistant shows backend errors', async () => {
    mockApi({
      '/auth/me': ME,
      '/ai/knowledge/query': () => ({
        status: 503,
        body: { detail: 'Knowledge retrieval is currently unavailable.' },
      }),
    })
    renderPage(<KnowledgePage />)

    ask('anything')

    expect(
      await screen.findByText('Knowledge retrieval is currently unavailable.'),
    ).toBeInTheDocument()
  })

  it('disables submission for empty questions', () => {
    mockApi({ '/auth/me': ME })
    renderPage(<KnowledgePage />)

    fireEvent.change(screen.getByRole('textbox'), {
      target: { value: '   ' },
    })

    expect(screen.getByRole('button', { name: 'Ask' })).toBeDisabled()
  })

  it('decision assistant shows execution status and an honest insufficient-evidence result', async () => {
    const skipped = (name: string, label: string) => ({
      name,
      label,
      ran: false,
      status: 'skipped',
      message: 'Not needed for this question.',
    })

    mockApi({
      '/auth/me': ME,
      '/ai/decision/query': {
        status: 'insufficient_evidence',
        question: 'forecast?',
        active_specialists: ['forecast'],
        steps: [
          { name: 'router', label: 'Request router', ran: true, status: 'ok', message: 'Activated: forecast' },
          skipped('analytics', 'Business analytics specialist'),
          {
            name: 'forecast',
            label: 'Revenue forecast specialist',
            ran: true,
            status: 'insufficient_data',
            message: 'Only 0 usable campaign row(s).',
          },
          skipped('knowledge', 'Knowledge retrieval specialist'),
          {
            name: 'synthesis',
            label: 'Synthesis',
            ran: true,
            status: 'insufficient_evidence',
            message: 'No usable evidence.',
          },
        ],
        report: {
          verified_facts: [],
          retrieved_evidence: [],
          predictions: ['No prediction available: Only 0 usable campaign row(s).'],
          recommendations: ['Collect at least 30 more usable campaign record(s).'],
        },
        final_answer: null,
        citations: [],
        message: 'None of the activated specialists (forecast) returned usable evidence.',
        synthesis_provider: 'template (no LLM configured)',
      },
    })
    renderPage(<DecisionPage />)

    ask('forecast?')

    expect(
      await screen.findByText('Not enough evidence to answer'),
    ).toBeInTheDocument()
    expect(screen.getByText('Revenue forecast specialist')).toBeInTheDocument()
    expect(screen.getAllByText('skipped')).toHaveLength(2)
    expect(
      screen.getByText('Collect at least 30 more usable campaign record(s).'),
    ).toBeInTheDocument()
    expect(screen.queryByText('Raw synthesis output')).not.toBeInTheDocument()
  })

  it('revenue prediction page reports insufficient data without inventing metrics', async () => {
    mockApi({
      '/auth/me': ME,
      '/ml/campaign-revenue/status': {
        use_case: 'Campaign revenue prediction',
        problem_type: 'Supervised regression',
        target: 'revenue_generated',
        features: ['budget', 'campaign_type'],
        excluded_columns: ['net_return'],
        model_type: 'DummyRegressor (mean baseline)',
        status: 'insufficient_data',
        row_count: 0,
        minimum_required: 30,
        recommended_for_production: 200,
        message: 'Only 0 usable campaign row(s) after cleaning. No model was trained.',
        metrics: null,
        prediction_available: false,
        prediction_unavailable_reason: 'Per-campaign predictions are not offered.',
      },
    })
    renderPage(<PredictionPage />)

    expect(
      await screen.findByText('Insufficient data, not trained'),
    ).toBeInTheDocument()
    expect(screen.getByText('No evaluation metrics')).toBeInTheDocument()
    expect(screen.queryByText('MAE')).not.toBeInTheDocument()
    expect(screen.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '0')
  })
})
