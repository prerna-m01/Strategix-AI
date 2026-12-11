import { useState, type FormEvent, type KeyboardEvent } from 'react'

// Mirrors the backend's AI_MAX_QUESTION_LENGTH default; the backend
// still validates independently.
export const MAX_QUESTION_LENGTH = 1000

export function QuestionForm({
  label,
  placeholder,
  examples,
  loading,
  onSubmit,
}: {
  label: string
  placeholder: string
  examples: string[]
  loading: boolean
  onSubmit: (question: string) => void
}) {
  const [question, setQuestion] = useState('')
  const trimmed = question.trim()
  const tooLong = trimmed.length > MAX_QUESTION_LENGTH

  function submitIfValid() {
    if (trimmed && !tooLong && !loading) {
      onSubmit(trimmed)
    }
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    submitIfValid()
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
      event.preventDefault()
      submitIfValid()
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
    >
      <label
        htmlFor="question"
        className="mb-2 block text-sm font-semibold text-slate-800"
      >
        {label}
      </label>
      <textarea
        id="question"
        rows={3}
        value={question}
        placeholder={placeholder}
        onChange={(event) => setQuestion(event.target.value)}
        onKeyDown={handleKeyDown}
        aria-describedby="question-help"
        aria-invalid={tooLong}
        className="w-full resize-y rounded-md border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-100"
      />
      <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
        <p
          id="question-help"
          className={`text-xs ${tooLong ? 'text-red-600' : 'text-slate-500'}`}
        >
          {tooLong
            ? `Questions are limited to ${MAX_QUESTION_LENGTH} characters (${trimmed.length} now).`
            : 'Ctrl+Enter to submit.'}
        </p>
        <button
          type="submit"
          disabled={!trimmed || tooLong || loading}
          className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? 'Working…' : 'Ask'}
        </button>
      </div>
      {examples.length > 0 && (
        <div className="mt-4 border-t border-slate-100 pt-3">
          <p className="mb-2 text-xs font-medium text-slate-500">
            Try an example
          </p>
          <div className="flex flex-wrap gap-2">
            {examples.map((example) => (
              <button
                key={example}
                type="button"
                disabled={loading}
                onClick={() => {
                  setQuestion(example)
                  onSubmit(example)
                }}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs text-slate-700 hover:border-brand-300 hover:bg-brand-50 disabled:opacity-50"
              >
                {example}
              </button>
            ))}
          </div>
        </div>
      )}
    </form>
  )
}
