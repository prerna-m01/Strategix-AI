import { askKnowledgeBase } from '../api/ai'
import { QuestionForm } from '../components/ai/QuestionForm'
import { AppShell } from '../components/layout/AppShell'
import { Notice } from '../components/ui/Notice'
import { useQuestion } from '../hooks/useQuestion'

const EXAMPLES = [
  'Who is the CEO of Corvane Group?',
  'Who are the clients?',
  'What was Data & Analytics revenue in 2025?',
  'Which campaigns are active?',
  'What does Health Communications do?',
]

// The backend prefixes each answer line with "[source > section]";
// only the answer text itself is shown.
const SOURCE_PREFIX = /^\[[^\]]+\]\s*/

function answerLines(answer: string): string[] {
  return answer
    .split('\n')
    .map((line) => line.replace(SOURCE_PREFIX, '').trim())
    .filter(Boolean)
}

export function KnowledgePage() {
  const { data, loading, error, submit } = useQuestion(askKnowledgeBase)

  return (
    <AppShell current="/knowledge">
      <div className="space-y-6">
        <Notice tone="info" title="What you can ask">
          Questions about the company (departments, staff, clients, projects, campaigns
          and yearly results) or about how this dashboard works. Answers are the
          best-matching lines found, shown word for word. It does not add up totals or
          spot trends: use Detailed analytics for those.
        </Notice>

        <QuestionForm
          label="Ask a question"
          placeholder="e.g. Who are our clients?"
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
              Looking for the answer…
            </p>
          )}

          {error && (
            <Notice tone="critical" title="The question could not be answered">
              {error}
            </Notice>
          )}

          {data && data.status !== 'answered' && (
            <Notice
              tone="warning"
              title={data.status === 'no_context' ? 'No answer found' : 'Nothing to search yet'}
            >
              Nothing matched this question. Try different words, or one of the examples
              above.
            </Notice>
          )}

          {data && data.status === 'answered' && data.answer && (
            <section
              aria-labelledby="answer-heading"
              className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <h2 id="answer-heading" className="text-sm font-semibold text-slate-800">
                Answer
              </h2>
              <ul className="space-y-2" aria-label="Answer">
                {answerLines(data.answer).map((line, index) => (
                  <li
                    key={index}
                    className="rounded-lg border border-brand-100 bg-brand-50/60 p-3 text-sm leading-relaxed text-slate-800"
                  >
                    {line}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {!data && !loading && !error && (
            <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              Ask a question or pick an example to see the answer here.
            </p>
          )}
        </div>
      </div>
    </AppShell>
  )
}
