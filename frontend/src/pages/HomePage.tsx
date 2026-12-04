import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookMarked,
  BookOpenCheck,
  FileText,
  Layers3,
  LibraryBig,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { api, ApiError } from '../api'
import { LookupForm } from '../components/LookupForm'
import { LookupResultView } from '../components/LookupResult'
import { ErrorState, LoadingState, EmptyState } from '../components/States'
import { TermCard } from '../components/TermCard'
import { useGlossary, useMeta } from '../hooks/useApiResources'
import type { LookupResult } from '../types'

function Stat({
  label,
  value,
  hint,
}: {
  label: string
  value: string | number
  hint?: string
}) {
  return (
    <div className="stat">
      <span>{label}</span>
      <strong>{value}</strong>
      {hint ? <em>{hint}</em> : null}
    </div>
  )
}

export default function HomePage() {
  const meta = useMeta()
  const glossary = useGlossary()
  const [query, setQuery] = useState('')
  const [level, setLevel] = useState('')
  const [lookup, setLookup] = useState<LookupResult | null>(null)
  const [lookupLoading, setLookupLoading] = useState(false)
  const [lookupError, setLookupError] = useState<string | null>(null)

  const levels = meta.data?.levels ?? glossary.data?.levels ?? []
  const effectiveLevel =
    level ||
    meta.data?.default_level ||
    glossary.data?.default_level ||
    levels[0] ||
    ''

  const exampleTerms = (glossary.data?.terms ?? [])
    .slice(0, 3)
    .map((term) => term.term)
  const featured = (glossary.data?.terms ?? []).slice(0, 6)
  const counts = meta.data?.counts

  const runLookup = async (term: string, requestedLevel: string) => {
    const trimmed = term.trim()
    setLookupError(null)
    if (!trimmed) {
      setLookupError('Enter a term or reviewed alias to look up.')
      return
    }
    setLookupLoading(true)
    try {
      const result = await api.lookup(trimmed, requestedLevel || undefined)
      setLookup(result)
    } catch (cause) {
      setLookup(null)
      setLookupError(
        cause instanceof ApiError
          ? cause.message
          : 'The lookup could not be completed. Try again.',
      )
    } finally {
      setLookupLoading(false)
    }
  }

  const handleSubmit = () => {
    void runLookup(query, effectiveLevel)
  }

  const handleSuggestion = (term: string) => {
    setQuery(term)
    void runLookup(term, effectiveLevel)
  }

  return (
    <div className="page-stack">
      <section className="hero" aria-labelledby="home-title">
        <div className="hero-copy">
          <span className="eyebrow">
            <LibraryBig size={14} aria-hidden="true" />
            {meta.data?.course.course_id ?? 'Reviewed course glossary'}
          </span>
          <h1 id="home-title">Find the word. Keep the meaning.</h1>
          <p>
            Wordbank is the reviewed vocabulary companion for{' '}
            {meta.data?.course.title ?? 'this course'}. Search a term or alias,
            choose a reading level, and study the definition, hint, and worked
            example exactly as the curriculum panel approved them.
          </p>
          <div className="hero-points">
            <span>
              <ShieldCheck size={15} aria-hidden="true" />
              Reviewed glossary only
            </span>
            <span>
              <BookOpenCheck size={15} aria-hidden="true" />
              Level-aware definitions
            </span>
            <span>
              <Sparkles size={15} aria-hidden="true" />
              No generated definitions
            </span>
          </div>

          <LookupForm
            query={query}
            level={effectiveLevel}
            levels={levels}
            onQueryChange={setQuery}
            onLevelChange={setLevel}
            onSubmit={handleSubmit}
            loading={lookupLoading}
            error={lookupError}
            exampleTerms={exampleTerms}
            maxTermCharacters={meta.data?.feedback.max_term_characters}
          />
        </div>

        <aside className="hero-card" aria-label="What is in the wordbank">
          <div className="hero-card-head">
            <span className="eyebrow">Inside the wordbank</span>
            <BookMarked size={17} aria-hidden="true" />
          </div>
          <p className="hero-card-lede">
            {meta.data?.course.description ??
              'A reviewed glossary for beginner computing learners.'}
          </p>
          <dl className="hero-facts">
            <div>
              <dt>
                <BookMarked size={15} aria-hidden="true" />
                Reviewed terms
              </dt>
              <dd>{counts ? counts.terms : '—'}</dd>
            </div>
            <div>
              <dt>
                <FileText size={15} aria-hidden="true" />
                Worked examples
              </dt>
              <dd>{counts ? counts.examples : '—'}</dd>
            </div>
            <div>
              <dt>
                <Layers3 size={15} aria-hidden="true" />
                Reading levels
              </dt>
              <dd>{counts ? counts.levels : '—'}</dd>
            </div>
          </dl>
          <div className="hero-card-foot">
            <span>
              {meta.data?.review.reviewed_by ?? 'Review provenance loading'}
            </span>
            {meta.data ? (
              <span>
                {meta.data.review.reviewed_at} · v{meta.data.course.version}
              </span>
            ) : null}
          </div>
        </aside>
      </section>

      {lookup ? (
        <div className="lookup-result-region" aria-live="polite">
          <LookupResultView result={lookup} onSuggestion={handleSuggestion} />
        </div>
      ) : null}

      {meta.loading && !meta.data ? (
        <LoadingState label="Loading the reviewed glossary overview" rows={2} />
      ) : meta.error ? (
        <ErrorState
          title="The glossary overview could not be loaded"
          message={meta.error}
          onRetry={meta.reload}
        />
      ) : meta.data ? (
        <section className="stats-strip" aria-label="Glossary facts">
          <Stat label="Reviewed terms" value={meta.data.counts.terms} hint="all entries" />
          <Stat
            label="Worked examples"
            value={meta.data.counts.examples}
            hint="reviewed, not generated"
          />
          <Stat
            label="Reading levels"
            value={meta.data.counts.levels}
            hint={meta.data.levels.join(' · ')}
          />
          <Stat
            label="Review status"
            value={meta.data.validation.ready ? 'Ready' : 'Review'}
            hint={`${meta.data.review.reviewed_by}`}
          />
        </section>
      ) : null}

      <section className="featured-section" aria-labelledby="featured-title">
        <div className="section-heading-row">
          <div>
            <span className="eyebrow">Start here</span>
            <h2 id="featured-title">Six entries from the reviewed glossary</h2>
            <p>
              The same deterministic entries used by the command line, with no
              popularity ranking or generated commentary.
            </p>
          </div>
          <Link to="/glossary" className="text-link">
            Browse all
            {glossary.data ? ` ${glossary.data.term_count}` : ''} entries
            <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>

        {glossary.loading && !glossary.data ? (
          <LoadingState label="Loading featured reviewed entries" rows={3} />
        ) : glossary.error ? (
          <ErrorState
            title="The reviewed glossary could not be loaded"
            message={glossary.error}
            onRetry={glossary.reload}
          />
        ) : featured.length > 0 ? (
          <div className="term-grid">
            {featured.map((term) => (
              <TermCard key={term.term_id} term={term} />
            ))}
          </div>
        ) : (
          <EmptyState
            title="No reviewed terms are available"
            message="The glossary loaded without any entries. No definitions can be shown."
            action={
              <Link to="/how-it-works" className="button button-secondary">
                Read the content rules
              </Link>
            }
          />
        )}
      </section>

      <section className="privacy-strip" aria-labelledby="home-privacy-title">
        <span className="section-icon" aria-hidden="true">
          <ShieldCheck size={19} />
        </span>
        <div>
          <span className="eyebrow">How Wordbank behaves</span>
          <h2 id="home-privacy-title">
            Reviewed wording in. Local feedback out.
          </h2>
          <p>
            A miss returns a not-found state and spelling suggestions drawn from
            the reviewed term list. Wordbank never generates a definition. Feedback
            is appended to a local JSONL file without the definition text.
          </p>
        </div>
        <Link to="/how-it-works" className="text-link">
          Read the content and privacy rules
          <ArrowRight size={15} aria-hidden="true" />
        </Link>
      </section>
    </div>
  )
}
