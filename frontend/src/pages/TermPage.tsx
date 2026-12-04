import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  BookOpenCheck,
  CheckCircle2,
  CircleHelp,
  FileText,
  Lightbulb,
  Link2,
  ShieldCheck,
} from 'lucide-react'
import { FeedbackForm } from '../components/FeedbackForm'
import { LevelPicker } from '../components/LevelPicker'
import { Pill } from '../components/Pill'
import { EmptyState, ErrorState, LoadingState } from '../components/States'
import { useMeta, useTerm } from '../hooks/useApiResources'
import type { TermDetail } from '../types'
import { formatLevel, levelTone, pluralise } from '../utils'

export default function TermPage() {
  const { termId = '' } = useParams()
  const meta = useMeta()
  const [level, setLevel] = useState('')
  const term = useTerm(termId, level || undefined)

  return (
    <>
      <Link to="/glossary" className="back-link">
        <ArrowLeft size={15} /> All glossary terms
      </Link>

      {term.loading && !term.data ? (
        <LoadingState label="Opening the reviewed entry" rows={5} />
      ) : term.error || !term.data ? (
        <ErrorState
          title="That entry could not be opened"
          message={term.error ?? 'The reviewed term was not found.'}
          onRetry={term.reload}
        />
      ) : (
        <TermDetailView
          term={term.data}
          selectedLevel={
            level || term.data.definition?.level || term.data.default_level
          }
          onLevelChange={setLevel}
          levels={meta.data?.levels ?? term.data.levels}
          ratings={meta.data?.feedback.ratings ?? ['helpful', 'not_helpful']}
          maxCommentCharacters={
            meta.data?.feedback.max_comment_characters ?? 500
          }
        />
      )}
    </>
  )
}

function TermDetailView({
  term,
  levels,
  selectedLevel,
  onLevelChange,
  ratings,
  maxCommentCharacters,
}: {
  term: TermDetail
  levels: string[]
  selectedLevel: string
  onLevelChange: (level: string) => void
  ratings: string[]
  maxCommentCharacters: number
}) {
  const definition = term.definition
  const related = term.related ?? []

  return (
    <div className="page-stack">
      <header className="term-detail-head">
        <div>
          <span className="eyebrow">
            <BookOpenCheck size={14} aria-hidden="true" /> Reviewed entry
          </span>
          <h1>{term.term}</h1>
          {term.aliases.length > 0 ? (
            <p className="term-aliases">Also reviewed as {term.aliases.join(', ')}</p>
          ) : null}
          <p className="term-detail-meta">
            {term.term_id} Â· {term.source} Â·{' '}
            {pluralise(term.example_count, 'worked example')}
          </p>
        </div>
        <Pill tone={definition ? levelTone(definition.level) : 'neutral'}>
          {definition ? `${formatLevel(definition.level)} definition` : 'No definition'}
        </Pill>
      </header>

      <div className="term-detail-layout">
        <div className="term-detail-main">
          {definition ? (
            <section className="panel" aria-labelledby="definition-title">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">Definition</span>
                  <h2 id="definition-title">What it means</h2>
                </div>
                <Pill tone="success">
                  <ShieldCheck size={12} aria-hidden="true" /> Reviewed wording
                </Pill>
              </div>
              <p className="term-definition">{definition.text}</p>
              <div className="readability-facts">
                <div>
                  <span>Words</span>
                  <strong>{definition.readability.word_count}</strong>
                </div>
                <div>
                  <span>Avg. sentence</span>
                  <strong>{definition.readability.average_sentence_words}</strong>
                </div>
                <div>
                  <span>Readability</span>
                  <strong>{definition.readability.flesch_reading_ease}</strong>
                </div>
                <div>
                  <span>Rule</span>
                  <strong>
                    {definition.meets_readability_rule ? 'Within limit' : 'Above limit'}
                  </strong>
                </div>
              </div>
              <p className="fine-print">
                The {formatLevel(definition.level).toLowerCase()} definition is
                capped at {definition.thresholds.max_words} words and{' '}
                {definition.thresholds.max_average_sentence_words} average words per
                sentence.
              </p>
              {definition.selection !== 'exact' ? (
                <div className="inline-note">
                  <CircleHelp size={16} aria-hidden="true" />
                  <span>{definition.note}</span>
                </div>
              ) : null}
            </section>
          ) : (
            <section className="panel">
              <EmptyState
                title="No definition at this level"
                message="The glossary does not contain a reviewed definition for this reading level. Try another level or consult the course team."
              />
            </section>
          )}

          {term.learning_hint ? (
            <section className="panel term-hint" aria-labelledby="hint-title">
              <Lightbulb size={19} aria-hidden="true" />
              <div>
                <span className="eyebrow">Learning hint</span>
                <h2 id="hint-title">A way to remember it</h2>
                <p>{term.learning_hint}</p>
              </div>
            </section>
          ) : null}

          {term.worked_examples.length > 0 ? (
            <section className="panel" aria-labelledby="examples-title">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">Worked example</span>
                  <h2 id="examples-title">See it in use</h2>
                </div>
                <FileText size={18} className="rail-icon" aria-hidden="true" />
              </div>
              <div className="worked-examples">
                {term.worked_examples.map((example) => (
                  <article key={example.title}>
                    <h3>{example.title}</h3>
                    <p className="example-scenario">{example.scenario}</p>
                    <ol>
                      {example.steps.map((step) => (
                        <li key={step}>{step}</li>
                      ))}
                    </ol>
                    <p className="example-takeaway">
                      <CheckCircle2 size={14} aria-hidden="true" /> {example.takeaway}
                    </p>
                  </article>
                ))}
              </div>
            </section>
          ) : null}

          {term.common_misconceptions.length > 0 ? (
            <section className="panel" aria-labelledby="misconceptions-title">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">Common misconception</span>
                  <h2 id="misconceptions-title">What to avoid</h2>
                </div>
                <AlertTriangle size={18} className="rail-icon" aria-hidden="true" />
              </div>
              <ul className="misconception-list">
                {term.common_misconceptions.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          ) : null}

          {related.length > 0 ? (
            <section className="panel" aria-labelledby="related-title">
              <div className="panel-head">
                <div>
                  <span className="eyebrow">Related reviewed terms</span>
                  <h2 id="related-title">Keep exploring</h2>
                </div>
                <Link2 size={18} className="rail-icon" aria-hidden="true" />
              </div>
              <div className="related-list">
                {related.map((item) => (
                  <Link
                    key={item.term_id ?? item.term}
                    to={item.term_id ? `/terms/${encodeURIComponent(item.term_id)}` : '/glossary'}
                    className="related-term"
                  >
                    {item.term} <ArrowRight size={14} />
                  </Link>
                ))}
              </div>
            </section>
          ) : null}
        </div>

        <aside className="term-detail-aside" aria-label="Reading levels and feedback">
          <section className="panel compact-panel">
            <span className="eyebrow">Reading level</span>
            <h2>Same term, different wording</h2>
            <p className="fine-print">
              This page displays the course default level. The full glossary
              includes a reviewed definition at each level where one is available.
            </p>
            <LevelPicker
              levels={levels}
              value={selectedLevel}
              onChange={onLevelChange}
            />
            <div className="level-definitions">
              {Object.entries(term.definitions).map(([key, item]) => (
                <div key={key}>
                  <Pill tone={levelTone(key)}>{formatLevel(key)}</Pill>
                  <p>{item.text}</p>
                </div>
              ))}
            </div>
          </section>

          <section className="term-provenance panel compact-panel">
            <span className="eyebrow">Provenance</span>
            <h2>Where this entry comes from</h2>
            <dl className="summary-list summary-list-stack">
              <div>
                <dt>Course</dt>
                <dd>{term.course.title}</dd>
              </div>
              <div>
                <dt>Reviewed by</dt>
                <dd>{term.review.reviewed_by}</dd>
              </div>
              <div>
                <dt>Reviewed at</dt>
                <dd>{term.review.reviewed_at}</dd>
              </div>
              <div>
                <dt>Source</dt>
                <dd>{term.glossary_source.name}</dd>
              </div>
            </dl>
            <p className="fine-print">
              No generated definitions. This entry is read from the reviewed
              glossary.
            </p>
          </section>

          <section className="panel compact-panel" aria-labelledby="feedback-title">
            <span className="eyebrow">Feedback</span>
            <h2 id="feedback-title">Was this entry useful?</h2>
            <FeedbackForm
              term={term.term}
              level={definition?.level ?? term.default_level}
              ratings={ratings}
              maxCommentCharacters={maxCommentCharacters}
            />
          </section>
        </aside>
      </div>
    </div>
  )
}

