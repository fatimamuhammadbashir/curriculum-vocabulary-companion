export function formatLevel(level: string): string {
  if (!level) return 'Unspecified'
  return level.charAt(0).toUpperCase() + level.slice(1)
}

export function formatRating(rating: string): string {
  if (rating === 'not_helpful') return 'Not quite helpful'
  if (rating === 'helpful') return 'Helpful'
  const words = rating.replaceAll('_', ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}

export function pluralise(
  count: number,
  singular: string,
  plural = `${singular}s`,
): string {
  return `${count} ${count === 1 ? singular : plural}`
}

export function matchesSearch(haystack: string, needle: string): boolean {
  return haystack.toLocaleLowerCase().includes(needle.trim().toLocaleLowerCase())
}

export function levelTone(
  level: string,
): 'accent' | 'info' | 'neutral' {
  if (level === 'beginner') return 'accent'
  if (level === 'intermediate') return 'info'
  return 'neutral'
}
