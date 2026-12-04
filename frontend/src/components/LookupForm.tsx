import { useId, type FormEvent } from 'react'
import { AlertCircle, LoaderCircle, Search } from 'lucide-react'
import { formatLevel } from '../utils'

interface LookupFormProps {
  query: string
  level: string
  levels: string[]
  onQueryChange: (value: string) => void
  onLevelChange: (value: string) => void
  onSubmit: () => void
  loading: boolean
  error: string | null
  exampleTerms: string[]
  maxTermCharacters?: number
}

export function LookupForm({
  query,
  level,
  levels,
  onQueryChange,
  onLevelChange,
  onSubmit,
  loading,
  error,
  exampleTerms,
  maxTermCharacters = 120,
}: LookupFormProps) {
  const id = useId()
  const inputId = `${id}-term`
  const levelId = `${id}-level`
  const errorId = `${id}-error`

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    onSubmit()
  }

  return (
    <form className="lookup-form" onSubmit={handleSubmit} noValidate>
      <div className="lookup-field">
        <label htmlFor={inputId}>Term or reviewed alias</label>
        <div className="input-with-icon">
          <Search size={18} aria-hidden="true" />
          <input
            id={inputId}
            type="search"
            value={query}
            onChange={(event) => onQueryChange(event.target.value)}
            placeholder="Search the reviewed glossary"
            autoComplete="off"
            maxLength={maxTermCharacters}
            aria-describedby={error ? errorId : undefined}
          />
        </div>
        <span className="field-hint">
          {exampleTerms.length > 0
            ? `Try ${exampleTerms.map((term) => `“${term}”`).join(', ')}. `
            : ''}
          Only reviewed terms and aliases are matched.
        </span>
      </div>

      <div className="lookup-field lookup-level">
        <label htmlFor={levelId}>Reading level</label>
        <select
          id={levelId}
          value={level}
          onChange={(event) => onLevelChange(event.target.value)}
        >
          {levels.map((item) => (
            <option key={item} value={item}>
              {formatLevel(item)}
            </option>
          ))}
        </select>
      </div>

      <button
        type="submit"
        className="button button-primary button-ask"
        disabled={loading || levels.length === 0}
      >
        {loading ? (
          <LoaderCircle size={16} className="spin" aria-hidden="true" />
        ) : (
          <Search size={16} aria-hidden="true" />
        )}
        {loading ? 'Looking up…' : 'Look up a term'}
      </button>

      {error ? (
        <div className="form-error lookup-error" id={errorId} role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          <span>{error}</span>
        </div>
      ) : null}
    </form>
  )
}
