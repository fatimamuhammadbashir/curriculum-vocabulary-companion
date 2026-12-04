import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookMarked,
  BookOpenCheck,
  CheckCircle2,
  FileText,
  Layers3,
  LockKeyhole,
  Search,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import { PageHeader } from '../components/PageHeader'
import { Pill } from '../components/Pill'
import { useMeta } from '../hooks/useApiResources'
import { formatLevel } from '../utils'

const stages = [
  {
    number: '01',
    title: 'A reviewed glossary is the only source',
    detail:
      'Definitions, aliases, learning hints, worked examples, related terms and misconceptions live in a course glossary that a named review panel approved. Wordbank reads that file; it does not generate definitions.',
  },
  {
    number: '02',
    title: 'One term, several reading levels',
    detail:
      'A term can have a beginner, intermediate and advanced definition. The lookup returns the requested level when available and explains any fallback instead of inventing a simpler wording.',
  },
  {
    number: '03',
    title: 'Readability is checked, not guessed',
    detail:
      'Each definition stores its word count, average sentence length and Flesch reading-ease score. The glossary review flags definitions that exceed the configured length rule for their level.',
  },
  {
    number: '04',
    title: 'Lookup is exact about what it knows',
    detail:
      'A match returns the reviewed entry. A near miss returns spelling suggestions from the reviewed term and alias list. An ambiguous alias shows the candidate terms rather than choosing one.',
  },
  {
    number: '05',
    title: 'Feedback stays local and minimal',
    detail:
      'The optional feedback form stores a rating, an optional comment and lookup metadata. Definition text is never copied into the feedback record.',
  },
]

export default function HowItWorksPage() {
  const meta = useMeta()

  return (
    <div className="page-stack">
      <PageHeader
        eyebrow="How it works"
        title="A glossary you can trust, and check."
        description="Wordbank is a reviewed vocabulary companion. Every definition and worked example is read from the course glossary; there is no generated definition and no hidden model."
        action={
          <Link to="/" className="button button-primary">
            <Search size={15} /> Look up a term
          </Link>
        }
      />

      <section className="guide-lede" aria-labelledby="principles-title">
        <div className="guide-lede-copy">
          <span className="eyebrow">Content principles</span>
          <h2 id="principles-title">Reviewed wording, visible provenance</h2>
          <ul className="principle-list">
            <li>
              <CheckCircle2 size={15} aria-hidden="true" />
              The course review panel owns every definition.
            </li>
            <li>
              <CheckCircle2 size={15} aria-hidden="true" />
              Reading levels use real reviewed variants, not paraphrases.
            </li>
            <li>
              <CheckCircle2 size={15} aria-hidden="true" />
              A miss is a miss; suggestions are labelled as starting points.
            </li>
            <li>
              <CheckCircle2 size={15} aria-hidden="true" />
              Feedback never stores the definition text.
            </li>
          </ul>
        </div>
        <aside className="guide-lede-side" aria-label="At a glance">
          <Pill tone="success">Reviewed glossary</Pill>
          <Pill tone="info">Level-aware definitions</Pill>
          <Pill tone="accent">Worked examples</Pill>
          <Pill tone="neutral">Local feedback</Pill>
        </aside>
      </section>

      <section className="guide-section" aria-labelledby="pipeline-title">
        <div className="guide-section-head">
          <span className="eyebrow">The path</span>
          <h2 id="pipeline-title">From a reviewed entry to a study page</h2>
        </div>
        <ol className="stage-list">
          {stages.map((stage) => (
            <li key={stage.number} className="stage-card">
              <div className="stage-head">
                <span className="stage-number" aria-hidden="true">
                  {stage.number}
                </span>
                <h3>{stage.title}</h3>
              </div>
              <p className="stage-detail">{stage.detail}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="guide-section" aria-labelledby="levels-title">
        <div className="guide-section-head">
          <span className="eyebrow">Reading levels</span>
          <h2 id="levels-title">What changes between levels</h2>
        </div>
        <div className="guide-columns">
          <div className="guide-panel">
            <span className="section-icon" aria-hidden="true">
              <Layers3 size={17} />
            </span>
            <span className="eyebrow">Definition length</span>
            <dl className="guide-facts">
              {meta.data
                ? Object.entries(meta.data.readability).map(([level, rule]) => (
                    <div key={level}>
                      <dt>{formatLevel(level)}</dt>
                      <dd>
                        {rule.max_words} words Â· {rule.max_average_sentence_words}{' '}
                        average words per sentence
                      </dd>
                    </div>
                  ))
                : null}
            </dl>
            <p className="guide-note">
              Readability figures are shown on each entry so a teacher can see the
              rule being applied. They are not a grade for the learner.
            </p>
          </div>
          <div className="guide-panel">
            <span className="section-icon" aria-hidden="true">
              <BookOpenCheck size={17} />
            </span>
            <span className="eyebrow">Fallback behaviour</span>
            <ul className="guide-list">
              <li>
                <strong>Exact definition</strong>
                <span>The requested level has a reviewed definition.</span>
              </li>
              <li>
                <strong>Fallback</strong>
                <span>
                  The requested level is unavailable, so the entry says which
                  level it is showing and why.
                </span>
              </li>
              <li>
                <strong>Unavailable</strong>
                <span>
                  No reviewed definition exists at any level; the page does not
                  invent one.
                </span>
              </li>
            </ul>
          </div>
        </div>
      </section>

      <section className="guide-section" aria-labelledby="lookup-title">
        <div className="guide-section-head">
          <span className="eyebrow">Lookup behaviour</span>
          <h2 id="lookup-title">Found, ambiguous, or honestly missing</h2>
        </div>
        <div className="guide-columns">
          <div className="guide-panel">
            <span className="section-icon" aria-hidden="true">
              <BookMarked size={17} />
            </span>
            <span className="eyebrow">Found</span>
            <p>
              The entry shows its definition, learning hint, worked examples,
              related terms and misconception. Provenance links the course
              version and review panel.
            </p>
          </div>
          <div className="guide-panel">
            <span className="section-icon" aria-hidden="true">
              <Search size={17} />
            </span>
            <span className="eyebrow">Not found or ambiguous</span>
            <p>
              Suggestions are drawn from the reviewed term and alias list. They
              are labelled as possible starting points, not definitions. An
              ambiguous alias shows the candidate terms for the learner to choose.
            </p>
          </div>
        </div>
      </section>

      <section className="guide-section" aria-labelledby="feedback-title">
        <div className="guide-section-head">
          <span className="eyebrow">Feedback and privacy</span>
          <h2 id="feedback-title">Useful signal without copying content</h2>
        </div>
        <div className="guide-columns">
          <div className="guide-panel">
            <span className="section-icon" aria-hidden="true">
              <LockKeyhole size={17} />
            </span>
            <span className="eyebrow">What is stored</span>
            <ul className="guide-list">
              <li>
                <strong>Stored</strong>
                <span>
                  Rating, optional comment, term, lookup status, requested and
                  returned level, and course version.
                </span>
              </li>
              <li>
                <strong>Not stored</strong>
                <span>
                  Definition text, worked examples, learner identity or any
                  analytics identifier.
                </span>
              </li>
            </ul>
          </div>
          <div className="guide-panel">
            <span className="section-icon" aria-hidden="true">
              <ShieldCheck size={17} />
            </span>
            <span className="eyebrow">Why it matters</span>
            <p>
              The feedback file is a local quality signal for the course team, not
              a student record. It cannot be used to reconstruct the glossary or
              identify who looked up a term.
            </p>
          </div>
        </div>
      </section>

      <section className="guide-section" aria-labelledby="limits-title">
        <div className="guide-section-head">
          <span className="eyebrow">Honest scope</span>
          <h2 id="limits-title">What Wordbank does not do</h2>
        </div>
        <ul className="guide-list guide-list-wide">
          <li>
            <strong>It does not generate definitions.</strong>
            <span>
              There is no language model in the lookup path. Missing content stays
              missing.
            </span>
          </li>
          <li>
            <strong>It does not teach a full lesson.</strong>
            <span>
              It provides vocabulary support, hints and examples supplied by the
              course team.
            </span>
          </li>
          <li>
            <strong>It does not score or assess.</strong>
            <span>
              Readability metrics describe the definition text, not the learner.
            </span>
          </li>
          <li>
            <strong>It does not replace the curriculum panel.</strong>
            <span>
              A new definition requires review and a new glossary version before it
              appears here.
            </span>
          </li>
        </ul>
      </section>

      <section className="privacy-banner" aria-labelledby="source-title">
        <span className="section-icon" aria-hidden="true">
          <FileText size={18} />
        </span>
        <div>
          <span className="eyebrow">Source</span>
          <h2 id="source-title">The reviewed glossary is the product</h2>
          <p>
            {meta.data
              ? `${meta.data.course.title} Â· version ${meta.data.course.version} Â· reviewed by ${meta.data.review.reviewed_by} on ${meta.data.review.reviewed_at}.`
              : 'Course and review provenance load with the glossary.'}{' '}
            Wordbank presents that content with search, level selection and a
            readable study page.
          </p>
        </div>
        <Link to="/glossary" className="text-link">
          Browse the glossary <ArrowRight size={14} />
        </Link>
      </section>

      <section className="guide-section cta-section">
        <div>
          <span className="eyebrow">Try it</span>
          <h2>Look up a term from the course</h2>
          <p>
            Try â€œalgorithmâ€, an alias, or a near miss to see the suggestions and
            provenance.
          </p>
        </div>
        <Link to="/" className="button button-primary">
          <Search size={15} /> Open Wordbank
        </Link>
        <Link to="/glossary" className="button button-secondary">
          <Sparkles size={15} /> Browse all terms
        </Link>
      </section>
    </div>
  )
}

