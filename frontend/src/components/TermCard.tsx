import { Link } from 'react-router-dom'
import { ArrowRight, FileText } from 'lucide-react'
import { Pill } from './Pill'
import type { GlossaryTerm } from '../types'
import { formatLevel, levelTone, pluralise } from '../utils'

export function TermCard({ term }: { term: GlossaryTerm }) {
  const definition = term.definition

  return (
    <article className="term-card">
      <div className="term-card-head">
        <div>
          <h3>
            <Link to={`/terms/${encodeURIComponent(term.term_id)}`}>
              {term.term}
            </Link>
          </h3>
          {term.aliases.length > 0 ? (
            <p className="term-aliases">Also: {term.aliases.join(', ')}</p>
          ) : null}
        </div>
        <Pill tone={definition ? levelTone(definition.level) : 'neutral'}>
          {definition ? formatLevel(definition.level) : 'No definition'}
        </Pill>
      </div>

      {definition ? (
        <p className="term-card-definition">{definition.text}</p>
      ) : (
        <p className="term-card-definition muted-note">
          No reviewed definition is available at this reading level.
        </p>
      )}

      <div className="term-card-meta">
        <span>
          <FileText size={14} aria-hidden="true" />
          {pluralise(term.example_count, 'worked example')}
        </span>
        <span>{term.term_id}</span>
      </div>

      <Link
        to={`/terms/${encodeURIComponent(term.term_id)}`}
        className="text-link term-card-link"
      >
        Open the entry
        <ArrowRight size={15} aria-hidden="true" />
      </Link>
    </article>
  )
}
