export interface ApiErrorShape {
  error: {
    type: string
    message: string
    field?: string
    details?: unknown
  }
}

export interface HealthResponse {
  status: string
  service: string
  app: string
  version: string
  term_count: number
  levels: string[]
  feedback_records: number
  glossary_ready: boolean
}

export interface Course {
  course_id: string
  title: string
  description: string
  review_status: string
  reviewed_by: string
  reviewed_at: string
  version: string
  source: string
}

export interface Review {
  status: string
  reviewed_by: string
  reviewed_at: string
  source: string
}

export interface GlossarySource {
  name: string
  format: string
}

export interface Readability {
  word_count: number
  sentence_count: number
  average_sentence_words: number
  long_word_count: number
  syllable_count: number
  flesch_reading_ease: number
  flesch_kincaid_grade: number
}

export interface Thresholds {
  max_words: number
  max_average_sentence_words: number
}

export interface Definition {
  text: string
  level: string
  readability: Readability
  thresholds: Thresholds
  meets_readability_rule: boolean
}

export interface DefinitionSelection extends Definition {
  selection: string
  note: string
}

export interface Meta {
  service: string
  app: string
  tagline: string
  version: string
  schema_version: string
  course: Course
  review: Review
  source: GlossarySource
  levels: string[]
  default_level: string
  readability: Record<string, Thresholds>
  feedback: {
    max_comment_characters: number
    max_term_characters: number
    ratings: string[]
  }
  counts: {
    terms: number
    examples: number
    levels: number
    feedback_records: number
  }
  validation: {
    ready: boolean
    critical_count: number
    warning_count: number
    requires_human_review: boolean
  }
  privacy: {
    local_only: boolean
    external_network_calls: boolean
    api_keys: boolean
    analytics: boolean
    definition_text_stored_in_feedback: boolean
  }
}

export interface GlossaryTerm {
  term_id: string
  term: string
  aliases: string[]
  available_levels: string[]
  definitions: Record<string, Definition>
  definition: DefinitionSelection | null
  learning_hint: string | null
  example_count: number
  related_terms: string[]
  common_misconceptions: string[]
  source: string
}

export interface GlossaryResponse {
  service: string
  app: string
  level: string
  levels: string[]
  default_level: string
  term_count: number
  course: Course
  review: Review
  source: GlossarySource
  terms: GlossaryTerm[]
}

export interface RelatedTerm {
  term_id: string | null
  term: string
  available_levels: string[]
}

export interface WorkedExample {
  title: string
  scenario: string
  steps: string[]
  takeaway: string
}

export interface TermDetail extends GlossaryTerm {
  service: string
  app: string
  requested_level: string
  levels: string[]
  default_level: string
  worked_examples: WorkedExample[]
  related: RelatedTerm[]
  course: Course
  review: Review
  glossary_source: GlossarySource
}

export interface SuggestionTerm {
  label: string
  term_id: string | null
  term: string
}

export interface AmbiguousCandidate {
  term_id: string
  term: string
  available_levels: string[]
}

export interface LookupCourse {
  course_id: string
  title: string
  version: string
}

export type LookupStatus =
  | 'found'
  | 'not_found'
  | 'ambiguous'
  | 'invalid_term'
  | 'definition_unavailable'

export interface LookupResult {
  status: LookupStatus
  term: string
  term_id?: string
  requested_level: string
  aliases?: string[]
  available_levels?: string[]
  definition: DefinitionSelection | null
  learning_hint: string | null
  worked_examples: WorkedExample[]
  related_terms: string[]
  related?: RelatedTerm[]
  common_misconceptions: string[]
  study_prompt: string | null
  source?: string
  course: LookupCourse
  review: Review
  message?: string
  suggestions?: string[]
  suggestion_terms?: SuggestionTerm[]
  candidates?: AmbiguousCandidate[]
}

export interface FeedbackRecord {
  schema_version: string
  feedback_id: string
  created_at: string
  term: string
  term_status: string
  term_id: string | null
  requested_level: string
  definition_level: string | null
  definition_selection: string | null
  rating: string
  comment: string | null
  glossary: {
    course_id: string
    version: string
    reviewed_at: string
  }
  privacy: {
    local_only: boolean
    definition_text_stored: boolean
  }
}

export interface FeedbackResponse {
  status: string
  feedback: FeedbackRecord
  feedback_records: number
}

export interface FeedbackPayload {
  term: string
  rating: string
  comment?: string
  level?: string
}
