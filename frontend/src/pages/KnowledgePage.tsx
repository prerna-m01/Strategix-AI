import { askKnowledgeBase } from '../api/ai'
import { CitationList } from '../components/ai/CitationList'
import { QuestionForm } from '../components/ai/QuestionForm'
import { AppShell } from '../components/layout/AppShell'
import { Notice } from '../components/ui/Notice'
import { StatusBadge } from '../components/ui/StatusBadge'
import { useQuestion } from '../hooks/useQuestion'

const EXAMPLES = [
  'Who is the CEO of Publicis Groupe?',
  'Who are the clients?',
  'What was Publicis revenue in 2024?',
  'What is Publicis Sapient?',
  'How do I load data?',
  'What are the known limitations?',
]

// The backend prefixes each answer line with "[source > section]".
const ANSWER_LINE = /^\[([^\]]+)\]\s*(.*)$/

function parseAnswer(answer: string) {
  return answer
    .split('\n')
    .filter((line) => line.trim())
    .map((line) => {
      const match = ANSWER_LINE.exec(line)
      return match
        ? { source: match[1], text: match[2] }
        : { source: '', text: line }
    })
}

export function KnowledgePage() {
  const { data, loading, error, submit } = useQuestion(askKnowledgeBase)

  return (
    <AppShell current="/knowledge">
      <div className="space-y-6">
        <Notice tone="info" title="What this assistant can and cannot answer">
          It searches the project documentation (README, architecture notes, data
          sources and the ML, RAG and agent write-ups) and the business records in the
          database (Publicis Groupe departments, employees, clients, projects,
          campaigns and KPIs). It quotes the best-matching lines verbatim, with their
          sources. No language model writes or rephrases the answer, and it does not
          calculate totals or trends: use Business Analytics for those.
        </Notice>

        <QuestionForm
          label="Ask the knowledge base"
          placeholder="e.g. Which features does the campaign revenue model use?"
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
              Searching the indexed documents…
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
              title={
                data.status === 'no_context'
                  ? 'No relevant documentation found'
                  : 'Nothing is indexed'
              }
            >
              {data.message} Searched {data.indexed_document_count} document(s) (
              {data.indexed_chunk_count} passages). Try wording that matches the
              documentation.
            </Notice>
          )}

          {data && data.status === 'answered' && (
            <section
              aria-labelledby="answer-heading"
              className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2
                  id="answer-heading"
                  className="text-sm font-semibold text-slate-800"
                >
                  Retrieved answer
                </h2>
                <div className="flex gap-2">
                  <StatusBadge tone="good">
                    {data.citations.length} source passage(s)
                  </StatusBadge>
                  <StatusBadge tone="neutral">Extractive · no LLM</StatusBadge>
                </div>
              </div>
              {data.answer && (
                <ul className="space-y-2" aria-label="Best-matching lines">
                  {parseAnswer(data.answer).map((line, index) => (
                    <li
                      key={index}
                      className="rounded-lg border border-blue-100 bg-blue-50/60 p-3"
                    >
                      <p className="text-sm leading-relaxed text-slate-800">
                        {line.text}
                      </p>
                      {line.source && (
                        <p className="mt-1 text-xs text-slate-500">{line.source}</p>
                      )}
                    </li>
                  ))}
                </ul>
              )}
              <h3 className="pt-2 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                Source passages, ranked by similarity to “{data.question}”
              </h3>
              <CitationList citations={data.citations} />
            </section>
          )}

          {!data && !loading && !error && (
            <p className="rounded-xl border border-dashed border-slate-300 p-8 text-center text-sm text-slate-500">
              Ask a question or pick an example to see cited passages here.
            </p>
          )}
        </div>
      </div>
    </AppShell>
  )
}
