import { askDecisionAssistant } from '../api/ai'
import { QuestionForm } from '../components/ai/QuestionForm'
import { AppShell } from '../components/layout/AppShell'
import { Notice } from '../components/ui/Notice'
import { StatusBadge, type StatusTone } from '../components/ui/StatusBadge'
import { useQuestion } from '../hooks/useQuestion'
import type { AgentStep, DecisionQueryResponse } from '../types/ai'

const EXAMPLES = [
  'What should we prioritise next?',
  'What are our biggest risks?',
  'How are our campaigns performing on budget versus revenue?',
  'Can we forecast campaign revenue yet?',
  'What are the latest department KPIs?',
]

function stepTone(step: AgentStep): StatusTone {
  if (['ok', 'answered', 'trained'].includes(step.status)) return 'good'
  if (step.status === 'error') return 'critical'
  return 'warning'
}

function StepList({ steps }: { steps: AgentStep[] }) {
  const ran = steps.filter((step) => step.ran)
  const skipped = steps.filter((step) => !step.ran)

  return (
    <>
      <ol className="space-y-2">
        {ran.map((step, index) => (
          <li
            key={step.name}
            className="flex gap-3 rounded-lg border border-slate-200 bg-white p-3"
          >
            <span
              aria-hidden="true"
              className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs font-semibold text-slate-600"
            >
              {index + 1}
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <p className="text-sm font-medium text-slate-800">{step.label}</p>
                <StatusBadge tone={stepTone(step)}>
                  {step.status.replace(/_/g, ' ')}
                </StatusBadge>
              </div>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-600">{step.message}</p>
            </div>
          </li>
        ))}
      </ol>
      {skipped.length > 0 && (
        <p className="mt-3 text-xs leading-relaxed text-slate-500">
          Not needed for this question: {skipped.map((step) => step.label).join(', ')}.
        </p>
      )}
    </>
  )
}

function ReportBlock({
  title,
  subtitle,
  items,
  empty,
}: {
  title: string
  subtitle: string
  items: string[]
  empty: string
}) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <h3 className="text-sm font-semibold text-slate-800">{title}</h3>
      <p className="mb-3 text-xs text-slate-500">{subtitle}</p>
      {items.length > 0 ? (
        <ul className="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-slate-700">
          {items.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-slate-400">{empty}</p>
      )}
    </section>
  )
}

function DecisionResult({ data }: { data: DecisionQueryResponse }) {
  const { report } = data
  // Claude writes a readable answer; the template only restates findings.
  const written = data.synthesis_provider.startsWith('Claude') && Boolean(data.final_answer)

  return (
    <div className="space-y-6">
      {data.status === 'insufficient_evidence' ? (
        <Notice tone="warning" title="Not enough evidence to answer">
          {data.message} No answer was generated. The details below show what each
          specialist found.
        </Notice>
      ) : written ? (
        <section
          aria-labelledby="decision-answer"
          className="rounded-xl border border-brand-100 bg-brand-50/60 p-5"
        >
          <h2 id="decision-answer" className="mb-2 text-sm font-semibold text-slate-800">
            Answer
          </h2>
          <p className="whitespace-pre-line text-sm leading-relaxed text-slate-800">
            {data.final_answer}
          </p>
          <p className="mt-3 text-xs text-slate-500">Written by {data.synthesis_provider} from the findings below.</p>
        </section>
      ) : (
        <Notice tone="good" title="Answer assembled from specialist output">
          Synthesis: {data.synthesis_provider}.
        </Notice>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="lg:col-span-1">
          <h2 className="mb-3 text-sm font-semibold text-slate-800">Execution</h2>
          <StepList steps={data.steps} />
        </section>

        <div className="grid grid-cols-1 gap-4 lg:col-span-2">
          <ReportBlock
            title="Verified facts"
            subtitle="Values read from the database by the specialists that ran."
            items={report.verified_facts}
            empty="No database figures were needed or found for this question."
          />
          <ReportBlock
            title="Retrieved evidence"
            subtitle="Relevant passages quoted from the documentation."
            items={report.retrieved_evidence.map((item) =>
              // Drop the "file.md (chunk 3): " source label; keep the passage.
              item.replace(/^.+? \(chunk \d+\): /, ''),
            )}
            empty="No documentation passages were retrieved."
          />
          <ReportBlock
            title="Predictions"
            subtitle="Reported by the revenue-model pipeline; no prediction is made without a trained model."
            items={report.predictions}
            empty="The forecast specialist did not run for this question."
          />
          <ReportBlock
            title="Recommendations (rule-based)"
            subtitle="Fixed rules applied to the facts above, not AI judgement."
            items={report.recommendations}
            empty="No rule matched the current data."
          />
        </div>
      </div>

      {data.final_answer && !written && (
        <details className="rounded-xl border border-slate-200 bg-white p-5 text-sm shadow-sm">
          <summary className="cursor-pointer font-semibold text-slate-800">
            Raw synthesis output
          </summary>
          <pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded-md bg-slate-50 p-3 text-xs text-slate-700">
            {data.final_answer}
          </pre>
        </details>
      )}
    </div>
  )
}

export function DecisionPage() {
  const { data, loading, error, submit } = useQuestion(askDecisionAssistant)

  return (
    <AppShell current="/decision">
      <div className="space-y-6">
        <Notice tone="info" title="How this works">
          Your question goes to the specialists it needs: finance, marketing, operations,
          risk, general business figures, the revenue forecast, and a search of the records
          and documentation. A strategy step then ranks what they recommend. They only read
          data. The answer below names what wrote it: Claude, or a fixed template.
        </Notice>

        <QuestionForm
          label="Ask a business question"
          placeholder="e.g. Which campaigns are returning less than their budget?"
          examples={EXAMPLES}
          loading={loading}
          onSubmit={submit}
        />

        <div aria-live="polite">
          {loading && (
            <p
              role="status"
              className="rounded-xl border border-slate-200 bg-white p-5 text-sm text-slate-500"
            >
              Running the specialist workflow…
            </p>
          )}
          {error && (
            <Notice tone="critical" title="The workflow could not run">
              {error}
            </Notice>
          )}
          {data && <DecisionResult data={data} />}
          {!data && !loading && !error && (
            <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              Results, evidence and execution status will appear here.
            </p>
          )}
        </div>
      </div>
    </AppShell>
  )
}
