import { GLOSSARY, type GlossaryKey } from '../../lib/glossary'

/**
 * Plain-language definitions of the finance words used on a page.
 * Closed by default so it stays out of the way for people who already
 * know the terms.
 */
export function Glossary({ terms }: { terms: GlossaryKey[] }) {
  return (
    <details className="group rounded-xl border border-brand-100 bg-brand-50/60 px-4 py-3">
      <summary className="cursor-pointer list-none text-sm font-medium text-brand-900 [&::-webkit-details-marker]:hidden">
        <span aria-hidden="true" className="mr-1.5 inline-block transition-transform group-open:rotate-90">
          ›
        </span>
        New to these terms? See what each word means
      </summary>
      <dl className="mt-3 grid grid-cols-1 gap-x-8 gap-y-3 sm:grid-cols-2">
        {terms.map((key) => (
          <div key={key}>
            <dt className="text-sm font-medium text-slate-800">{GLOSSARY[key].term}</dt>
            <dd className="text-sm text-slate-600">{GLOSSARY[key].meaning}</dd>
          </div>
        ))}
      </dl>
    </details>
  )
}
