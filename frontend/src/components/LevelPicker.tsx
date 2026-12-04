import { formatLevel } from '../utils'

export function LevelPicker({
  levels,
  value,
  onChange,
  label = 'Reading level',
  disabled = false,
}: {
  levels: string[]
  value: string
  onChange: (level: string) => void
  label?: string
  disabled?: boolean
}) {
  return (
    <div className="level-picker" role="group" aria-label={label}>
      {levels.map((level) => (
        <button
          key={level}
          type="button"
          className={`level-option ${value === level ? 'active' : ''}`}
          aria-pressed={value === level}
          onClick={() => onChange(level)}
          disabled={disabled}
        >
          {formatLevel(level)}
        </button>
      ))}
    </div>
  )
}
