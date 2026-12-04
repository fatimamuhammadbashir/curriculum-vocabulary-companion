import { Link } from 'react-router-dom'
import { ArrowLeft, Compass } from 'lucide-react'

export default function NotFound() {
  return (
    <section className="empty-state not-found">
      <span className="empty-icon" aria-hidden="true">
        <Compass size={24} />
      </span>
      <span className="eyebrow">404</span>
      <h3>That word is not in the wordbank.</h3>
      <p>
        The page may have moved. Return to the lookup page or browse the reviewed
        glossary.
      </p>
      <div className="not-found-actions">
        <Link to="/" className="button button-primary">
          <ArrowLeft size={15} /> Back to lookup
        </Link>
        <Link to="/glossary" className="button button-secondary">
          Browse the glossary
        </Link>
      </div>
    </section>
  )
}
