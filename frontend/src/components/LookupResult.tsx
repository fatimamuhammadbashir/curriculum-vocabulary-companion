import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  CircleHelp,
  Lightbulb,
  MessageSquareText,
  SpellCheck2,
} from 'lucide-react'
import { Pill } from './Pill'
import type { LookupResult } from '../types'
import { formatLevel, levelTone, pluralise } from '../utils'

function definitionMeta(result: LookupResult) {
  const definition = result.definition
  if (!definition) return null
  return (
    <div className="lookup-definition-meta">
      <Pill tone={levelTone(definition.level)}>
        {formatLevel(definition.level)} definition
      </Pill>
      <span>
        {pluralise(definition.readability.word_count, 'word')} ·{' '}
        {definition.meets_readability_rule
          ? 'within'
          : 'above'}{' '}
        the {formatLevel(definition.level).toLocaleLowerCase()} readability rule
        (max {definition.thresholds.max_words} words)
      </span>
    </div>
  )
}

export function LookupResultView({
  result,
  onSuggestion,
}: {
  result: LookupResult
  onSuggestion?: (term: string) => void
}) {
  const status = result.status
  const suggestionTerms = result.suggestion_terms ?? []
  const rawSuggestions = result.suggestions ?? []

  if (status === 'found' && result.definition) {
    return (
      <section
        className="lookup-result lookup-result-found"
        aria-labelledby="lookup-result-title"
      >
        <div className="lookup-result-head">
          <div>
            <span className="eyebrow">
              <CheckCircle2 size={14} aria-hidden="true" />
              Reviewed entry found
            </span>
            <h2 id="lookup-result-title">
              <Link to={`/terms/${encodeURIComponent(result.term_id ?? '')}`}>
                {result.term}
              </Link>
            </h2>
            {result.aliases && result.aliases.length > 0 ? (
              <p className="alias-line">
                Also reviewed as {result.aliases.join(', ')}
              </p>
            ) : null}
          </div>
          <Pill tone="success">Reviewed content</Pill>
        </div>

        <p className="definition-lead">{result.definition.text}</p>
        {definitionMeta(result)}
        {result.definition.selection !== 'exact' ? (
          <p className="selection-note">{result.definition.note}</p>
        ) : null}

        {result.learning_hint ? (
          <div className="inline-hint">
            <Lightbulb size={17} aria-hidden="true" />
            <p>
              <strong>Learning hint.</strong> {result.learning_hint}
            </p>
          </div>
        ) : null}

        <div className="lookup-result-actions">
          <Link
            to={`/terms/${encodeURIComponent(result.term_id ?? '')}`}
            className="button button-primary"
          >
            <BookOpen size={16} aria-hidden="true" />
            Open full entry
          </Link>
          <span className="muted-note">
            {pluralise(result.worked_examples.length, 'reviewed worked example')}
            {result.related_terms.length > 0
              ? ` · related to ${result.related_terms.slice(0, 3).join(', ')}`
              : ''}
          </span>
        </div>
      </section>
    )
  }

  if (status === 'not_found') {
    return (
      <section
        className="lookup-result lookup-result-miss"
        aria-labelledby="lookup-result-title"
      >
        <div className="lookup-result-head">
          <div>
            <span className="eyebrow">
              <CircleHelp size={14} aria-hidden="true" />
              Not in the wordbank
            </span>
            <h2 id="lookup-result-title">
              No reviewed entry for “{result.term}”
            </h2>
          </div>
          <Pill tone="warning">No definition generated</Pill>
        </div>
        <p>{result.message}</p>
        {suggestionTerms.length > 0 ? (
          <div className="suggestion-block">
            <span className="suggestion-label">
              <SpellCheck2 size={15} aria-hidden="true" />
              Reviewed terms you may have meant
            </span>
            <div className="suggestion-list">
              {suggestionTerms.map((suggestion) =>
                suggestion.term_id ? (
                  <Link
                    key={`${suggestion.label}-${suggestion.term_id}`}
                    to={`/terms/${encodeURIComponent(suggestion.term_id)}`}
                    className="suggestion-chip"
                    title={`Open the reviewed entry for ${suggestion.term}`}
                  >
                    {suggestion.label}
                    <ArrowRight size={14} aria-hidden="true" />
                  </Link>
                ) : (
                  <button
                    key={suggestion.label}
                    type="button"
                    className="suggestion-chip"
                    onClick={() => onSuggestion?.(suggestion.label)}
                  >
                    {suggestion.label}
                  </button>
                ),
              )}
            </div>
            <p className="muted-note">
              A suggestion points to a reviewed term. It is not a generated
              definition.
            </p>
          </div>
        ) : rawSuggestions.length > 0 ? (
          <div className="suggestion-list">
            {rawSuggestions.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                className="suggestion-chip"
                onClick={() => onSuggestion?.(suggestion)}
              >
                {suggestion}
              </button>
            ))}
          </div>
        ) : (
          <p className="muted-note">
            Browse the glossary to check the reviewed term list.
          </p>
        )}
        <div className="lookup-result-actions">
          <Link to="/glossary" className="button button-secondary">
            Browse the glossary
            <ArrowRight size={15} aria-hidden="true" />
          </Link>
        </div>
      </section>
    )
  }

  if (status === 'ambiguous') {
    return (
      <section
        className="lookup-result lookup-result-miss"
        aria-labelledby="lookup-result-title"
      >
        <div className="lookup-result-head">
          <div>
            <span className="eyebrow">
              <MessageSquareText size={14} aria-hidden="true" />
              More than one match
            </span>
            <h2 id="lookup-result-title">Which “{result.term}” did you mean?</h2>
          </div>
          <Pill tone="warning">No definition generated</Pill>
        </div>
        <p>{result.message}</p>
        <div className="candidate-list">
          {(result.candidates ?? []).map((candidate) => (
            <Link
              key={candidate.term_id}
              to={`/terms/${encodeURIComponent(candidate.term_id)}`}
              className="candidate-link"
            >
              <span>{candidate.term}</span>
              <small>{candidate.term_id}</small>
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
          ))}
        </div>
      </section>
    )
  }

  if (status === 'definition_unavailable') {
    return (
      <section
        className="lookup-result lookup-result-miss"
        aria-labelledby="lookup-result-title"
      >
        <div className="lookup-result-head">
          <div>
            <span className="eyebrow">
              <CircleHelp size={14} aria-hidden="true" />
              Reviewed term, level unavailable
            </span>
            <h2 id="lookup-result-title">{result.term}</h2>
          </div>
          <Pill tone="warning">No definition generated</Pill>
        </div>
        <p>{result.message}</p>
        {result.available_levels && result.available_levels.length > 0 ? (
          <p className="muted-note">
            Reviewed levels: {result.available_levels.map(formatLevel).join(', ')}.
          </p>
        ) : null}
        <div className="lookup-result-actions">
          {result.term_id ? (
            <Link
              to={`/terms/${encodeURIComponent(result.term_id)}`}
              className="button button-primary"
            >
              Open the reviewed entry
              <ArrowRight size={15} aria-hidden="true" />
            </Link>
          ) : null}
        </div>
      </section>
    )
  }

  return (
    <section
      className="lookup-result lookup-result-miss"
      aria-labelledby="lookup-result-title"
    >
      <div className="lookup-result-head">
        <div>
          <span className="eyebrow">
            <CircleHelp size={14} aria-hidden="true" />
            Lookup needs a term
          </span>
          <h2 id="lookup-result-title">Enter a term to look up</h2>
        </div>
      </div>
      <p>{result.message}</p>
    </section>
  )
}
