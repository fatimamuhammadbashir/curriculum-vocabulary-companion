import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BookMarked,
  BookOpenCheck,
  Search,
  ShieldCheck,
} from 'lucide-react'
import { LevelPicker } from '../components/LevelPicker'
import { PageHeader } from '../components/PageHeader'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { TermCard } from '../components/TermCard'
import { useGlossary, useMeta } from '../hooks/useApiResources'
import { formatLevel, matchesSearch, pluralise } from '../utils'

export default function GlossaryPage() {
  const meta = useMeta()
  const [level, setLevel] = useState('')
  const [query, setQuery] = useState('')

  const levels = meta.data?.levels ?? []
  const effectiveLevel =
    level || meta.data?.default_level || levels[0] || ''
  const glossary = useGlossary(effectiveLevel || undefined)

  const visible = useMemo(() => {
    const terms = glossary.data?.terms ?? []
    const needle = query.trim()
    if (!needle) return terms
    return terms.filter((term) =>
      matchesSearch(
        [
          term.term,
          ...term.aliases,
          term.definition?.text ?? '',
          ...term.related_terms,
        ].join(' '),
        needle,
      ),
    )
  }, [glossary.data, query])

  const examples = (glossary.data?.terms ?? []).reduce(
    (total, term) => total + term.example_count,
    0,
  )

  return (
    <>
      <PageHeader
        eyebrow="Reviewed glossary"
        title="Every term the course panel approved."
        description="Browse the full reviewed wordbank for the course. Definitions change with the reading level, but every version comes from the same approved glossary."
        action={
          <Link to="/" className="button button-secondary">
            <Search size={15} /> Look up a term
          </Link>
        }
      />

      {glossary.data ? (
        <>
          <section className="stats-strip" aria-label="Glossary facts">
            <div className="stat">
              <span>Terms</span>
              <strong>{glossary.data.term_count}</strong>
              <em>Reviewed entries</em>
            </div>
            <div className="stat">
              <span>Worked examples</span>
              <strong>{examples}</strong>
              <em>Supplied by the glossary</em>
            </div>
            <div className="stat">
              <span>Reading levels</span>
              <strong>{glossary.data.levels.length}</strong>
              <em>{glossary.data.levels.map(formatLevel).join(' Â· ')}</em>
            </div>
            <div className="stat">
              <span>Review status</span>
              <strong>Reviewed</strong>
              <em>{glossary.data.review.reviewed_by}</em>
            </div>
          </section>

          <div className="glossary-toolbar">
            <div className="search-field">
              <Search size={16} aria-hidden="true" />
              <label htmlFor="glossary-search" className="visually-hidden">
                Search the glossary
              </label>
              <input
                id="glossary-search"
                type="search"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Search a term, alias or definition"
              />
            </div>
            <LevelPicker
              levels={glossary.data.levels}
              value={effectiveLevel}
              onChange={setLevel}
              disabled={glossary.loading}
            />
            <span className="result-count">
              {visible.length} of {glossary.data.term_count}
            </span>
          </div>
        </>
      ) : null}

      {glossary.loading ? (
        <LoadingState label="Loading the reviewed glossary" rows={4} />
      ) : glossary.error ? (
        <ErrorState
          title="The glossary could not be loaded"
          message={glossary.error}
          onRetry={glossary.reload}
        />
      ) : glossary.data && glossary.data.terms.length === 0 ? (
        <EmptyState
          icon={<BookMarked size={22} />}
          title="No reviewed terms are available"
          message="The glossary loaded without entries. No definitions can be shown."
          action={
            <Link to="/how-it-works" className="button button-secondary">
              Read the content rules
            </Link>
          }
        />
      ) : visible.length === 0 ? (
        <EmptyState
          icon={<Search size={22} />}
          title="No terms match that search"
          message="Try a different spelling, an alias, or clear the search box."
          action={
            <button
              type="button"
              className="button button-secondary"
              onClick={() => setQuery('')}
            >
              Clear search
            </button>
          }
        />
      ) : (
        <section className="term-grid" aria-label="Glossary terms">
          {visible.map((term) => (
            <TermCard key={term.term_id} term={term} />
          ))}
        </section>
      )}

      {glossary.data ? (
        <section className="privacy-strip" aria-label="Glossary provenance">
          <span className="section-icon" aria-hidden="true">
            <ShieldCheck size={18} />
          </span>
          <div>
            <span className="eyebrow">Source</span>
            <h2>Reviewed, not generated</h2>
            <p>
              {glossary.data.course.title} Â· version{' '}
              {glossary.data.course.version} Â· reviewed by{' '}
              {glossary.data.review.reviewed_by}. Showing{' '}
              {pluralise(visible.length, 'term')} at{' '}
              {formatLevel(effectiveLevel).toLowerCase()} level. Definitions and
              examples are read directly from the reviewed glossary file.
            </p>
          </div>
          <Link to="/how-it-works" className="text-link">
            <BookOpenCheck size={15} /> Content rules
          </Link>
        </section>
      ) : null}
    </>
  )
}

