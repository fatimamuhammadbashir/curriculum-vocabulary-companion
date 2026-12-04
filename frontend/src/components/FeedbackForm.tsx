import { useId, useState, type FormEvent } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  LoaderCircle,
  LockKeyhole,
  Send,
} from 'lucide-react'
import { api, ApiError } from '../api'
import type { FeedbackRecord } from '../types'
import { formatLevel, formatRating } from '../utils'

interface FeedbackFormProps {
  term: string
  level: string
  ratings: string[]
  maxCommentCharacters: number
}

export function FeedbackForm({
  term,
  level,
  ratings,
  maxCommentCharacters,
}: FeedbackFormProps) {
  const id = useId()
  const [rating, setRating] = useState('')
  const [comment, setComment] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [fieldError, setFieldError] = useState<string | undefined>()
  const [stored, setStored] = useState<FeedbackRecord | null>(null)

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setError(null)
    setFieldError(undefined)
    if (!rating) {
      setError('Choose a rating before sending feedback.')
      return
    }
    if (comment.length > maxCommentCharacters) {
      setError(
        `The comment must be ${maxCommentCharacters} characters or fewer.`,
      )
      return
    }

    setSubmitting(true)
    try {
      const response = await api.feedback({
        term,
        rating,
        comment,
        level,
      })
      setStored(response.feedback)
      setRating('')
      setComment('')
    } catch (cause) {
      if (cause instanceof ApiError) {
        setError(cause.message)
        setFieldError(cause.field)
      } else {
        setError('The feedback could not be stored locally. Try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  if (stored) {
    return (
      <div className="feedback-success" role="status" aria-live="polite">
        <span className="feedback-success-icon" aria-hidden="true">
          <CheckCircle2 size={22} />
        </span>
        <div>
          <h3>Feedback stored on this machine</h3>
          <p>
            Reference <code>{stored.feedback_id}</code> for “{stored.term}” ·{' '}
            {formatRating(stored.rating)} · {formatLevel(stored.requested_level)}.
          </p>
          <p className="muted-note">
            Definitions are never copied into the feedback file. The JSONL record
            contains only lookup metadata, the rating, and your optional comment.
          </p>
          <button
            type="button"
            className="button button-secondary"
            onClick={() => setStored(null)}
          >
            Send another response
          </button>
        </div>
      </div>
    )
  }

  return (
    <form className="feedback-form" onSubmit={handleSubmit} noValidate>
      <fieldset className="feedback-fieldset">
        <legend>How useful was this entry?</legend>
        <div className="rating-options">
          {ratings.map((item) => (
            <label key={item} className="rating-option">
              <input
                type="radio"
                name={`${id}-rating`}
                value={item}
                checked={rating === item}
                onChange={(event) => setRating(event.target.value)}
              />
              <span>{formatRating(item)}</span>
            </label>
          ))}
        </div>
        {fieldError === 'rating' ? (
          <p className="field-error">Choose one of the reviewed rating options.</p>
        ) : null}
      </fieldset>

      <div className="field">
        <div className="field-label-row">
          <label htmlFor={`${id}-comment`}>Optional comment</label>
          <span className="char-count char-neutral">
            {comment.length} / {maxCommentCharacters}
          </span>
        </div>
        <textarea
          id={`${id}-comment`}
          value={comment}
          onChange={(event) => setComment(event.target.value)}
          maxLength={maxCommentCharacters}
          placeholder="What helped, or what was missing?"
          aria-describedby={fieldError === 'comment' ? `${id}-comment-error` : undefined}
        />
        {fieldError === 'comment' ? (
          <p className="field-error" id={`${id}-comment-error`}>
            The comment is longer than the local limit.
          </p>
        ) : null}
      </div>

      {error ? (
        <div className="form-error" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          <span>{error}</span>
        </div>
      ) : null}

      <div className="feedback-actions">
        <button
          type="submit"
          className="button button-primary"
          disabled={submitting}
        >
          {submitting ? (
            <LoaderCircle size={16} className="spin" aria-hidden="true" />
          ) : (
            <Send size={16} aria-hidden="true" />
          )}
          {submitting ? 'Sending…' : 'Send feedback'}
        </button>
        <span className="privacy-inline">
          <LockKeyhole size={14} aria-hidden="true" />
          Stored locally · no definition text
        </span>
      </div>
    </form>
  )
}
