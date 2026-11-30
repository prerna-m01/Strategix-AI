import type { Citation } from '../../types/ai'

export function CitationList({ citations }: { citations: Citation[] }) {
  return (
    <ol className="space-y-3">
      {citations.map((citation, index) => (
        <li
          key={`${citation.source_path}-${citation.chunk_index}`}
          className="rounded-lg border border-slate-200 bg-slate-50 p-4"
        >
          <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
            <p className="text-sm font-semibold text-slate-800">
              [{index + 1}] {citation.section || citation.title}
            </p>
            <p className="text-xs text-slate-500">
              <code>{citation.source_path}</code> · passage{' '}
              {citation.chunk_index} · similarity {citation.score.toFixed(3)}
            </p>
          </div>
          <blockquote className="border-l-2 border-blue-300 pl-3 text-sm leading-relaxed whitespace-pre-line text-slate-700">
            {citation.excerpt}
          </blockquote>
        </li>
      ))}
    </ol>
  )
}
