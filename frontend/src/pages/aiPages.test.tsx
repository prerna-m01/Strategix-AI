import { fireEvent, render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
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
  afterEach(() => {
    localStorage.clear()
    vi.unstubAllGlobals()
  })

  it('knowledge assistant shows the answer without where it came from', async () => {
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

    // The answer line appears once; its "[README.md]" source prefix and
    // the source passages are not shown.
    expect(await screen.findAllByText(CITATION.excerpt)).toHaveLength(1)
    expect(screen.getByRole('list', { name: 'Answer' })).toBeInTheDocument()
    expect(screen.queryByText(/README\.md/)).not.toBeInTheDocument()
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

    expect(await screen.findByText('No answer found')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Answer' })).not.toBeInTheDocument()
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
    expect(
      screen.getByText(/Not needed for this question: Business analytics specialist, Knowledge/),
    ).toBeInTheDocument()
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
        model_type: 'Gradient boosting (log scale), checked against a mean baseline',
        status: 'insufficient_data',
        row_count: 0,
        minimum_required: 30,
        recommended_for_production: 200,
        message: 'Only 0 usable campaign row(s) after cleaning. No model was trained.',
        metrics: null,
        baseline_metrics: null,
        beats_baseline: false,
        drivers: [],
        feature_options: {},
        prediction_available: false,
        prediction_unavailable_reason: 'Not enough finished campaigns to train a model yet.',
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

  it('revenue estimator shows the model accuracy and an estimate with a range', async () => {
    const metrics = { mae: 178000, rmse: 242000, r2: 0.72, n_train: 527, n_test: 132 }
    mockApi({
      '/auth/me': ME,
      '/ml/campaign-revenue/status': {
        use_case: 'Campaign revenue prediction',
        problem_type: 'Supervised regression',
        target: 'revenue_generated',
        features: ['budget', 'campaign_type', 'project_type', 'client_industry'],
        excluded_columns: [],
        model_type: 'Gradient boosting',
        status: 'trained',
        row_count: 659,
        minimum_required: 30,
        recommended_for_production: 200,
        message: 'Trained.',
        metrics,
        baseline_metrics: { ...metrics, mae: 361000, r2: -0.01 },
        beats_baseline: true,
        drivers: [
          { feature: 'budget', importance: 0.84 },
          { feature: 'campaign_type', importance: 0.12 },
        ],
        feature_options: {
          campaign_type: ['Email', 'Search'],
          project_type: ['Brand Strategy'],
          client_industry: ['Retail'],
        },
        prediction_available: true,
        prediction_unavailable_reason: '',
      },
      '/ml/campaign-revenue/estimate': {
        estimate: 476781,
        low: 276270,
        high: 749499,
        currency: 'USD',
      },
    })
    renderPage(<PredictionPage />)

    expect(
      // Session check, then the model status: allow for slower CI machines.
      await screen.findByText(
        /typical error \$178K, 51% smaller than guessing the average/,
        {},
        { timeout: 5000 },
      ),
    ).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Estimate revenue' }))

    expect(await screen.findByText('$476,781', {}, { timeout: 5000 })).toBeInTheDocument()
    expect(screen.getByText('Likely between $276,270 and $749,499')).toBeInTheDocument()
    expect(screen.getByText('That is $2.38 back for every $1 spent')).toBeInTheDocument()
  })
})
