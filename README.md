# Curriculum Vocabulary Companion

A local Python prototype that helps beginner learners look up reviewed course
vocabulary, read learner-level definitions, study worked examples, and leave
feedback. It is intentionally small and rule-based: every definition and
example comes from a reviewed glossary, and the tool never invents content for
an unknown term.

Project 7 is **published** at
[github.com/fatimamuhammadbashir/curriculum-vocabulary-companion](https://github.com/fatimamuhammadbashir/curriculum-vocabulary-companion).

## Problem

Technical terms can stop new learners before they reach the actual lesson. A
plain search engine may return inconsistent or invented explanations. This
prototype keeps a reviewed course glossary as the source of truth and makes the
boundary between "reviewed content" and "not found" visible.

## Core features

1. **Course glossary** - 12 reviewed computing terms with aliases, learning
   hints, related terms, common misconceptions, worked examples, and review
   provenance.
2. **Definition retrieval** - normalized exact matching and alias matching,
   with deterministic spelling suggestions for misses.
3. **Worked examples** - reviewed examples are shown step by step; if none were
   reviewed, the tool says so and does not generate one.
4. **Feedback capture** - known and unknown term feedback is appended to a
   local JSONL file with a stable, content-derived ID. Definitions are never
   copied into feedback.

## Requirements

- Python 3.10 or newer.
- Standard library only. There are no third-party dependencies, network calls,
  API keys, or credentials.

```text
requirements.txt   # intentionally contains no packages
```

## Live demo

**Wordbank:** https://fip-wordbank.vercel.app

The deployment is a static Vite build plus one Vercel Python function. Vercel functions use ephemeral `/tmp` storage, so feedback records on the live site may reset when a function instance recycles. Use the local browser server for persistent data.

## Browser application (Wordbank)

The React client covers term lookup, the reviewed glossary, level-aware definitions, worked examples, related terms, provenance and local feedback.

```bash
cd frontend
npm install
npm run build
cd ..
python vocab.py serve-ui
```

Open `http://127.0.0.1:8000`. For frontend development, run the API in one terminal and `npm run dev` in `frontend/` (port 5178).

## Quick start

Run commands from the project root:

```powershell
python -B -X utf8 vocab.py glossary
python -B -X utf8 vocab.py lookup algorithm --level beginner
python -B -X utf8 vocab.py lookup "application programming interface" --level intermediate
python -B -X utf8 vocab.py example debugging
python -B -X utf8 vocab.py validate
```

Unknown terms return a non-zero exit code and no definition:

```powershell
python -B -X utf8 vocab.py lookup algoritm --level beginner
# Status: not_found
# Definition: not available (no definition was generated).
# Suggestions: algorithm
```

Feedback is stored under `var/feedback/feedback.jsonl` by default. Use a
temporary directory when trying the command:

```powershell
python -B -X utf8 vocab.py feedback algorithm --rating helpful `
  --comment "The worked example made the steps clear." `
  --feedback-dir var/try-feedback
```

`var/` is ignored by Git. Feedback is local only.

Add `--json` after a subcommand for machine-readable output:

```powershell
python -B -X utf8 vocab.py lookup algorithm --level beginner --json
python -B -X utf8 vocab.py validate --json
```

## Commands

| Command | Purpose | Exit behavior |
| --- | --- | --- |
| `glossary` | List reviewed terms, levels, aliases, and example counts. | `0` |
| `lookup TERM [--level LEVEL]` | Select a reviewed definition at the learner level. | `0` when found, `1` for unknown, ambiguous, or unavailable definitions |
| `example TERM` | Show reviewed worked examples. | `0` when examples exist, `1` otherwise |
| `feedback TERM --rating RATING [--comment TEXT]` | Capture local feedback for a known or unknown term. | `0` when stored, `2` for invalid input or storage failure |
| `validate` | Check review metadata, structure, references, and readability. | `0` when ready, `1` when critical issues exist |

Common options:

- `--config PATH` - JSON configuration file; defaults to the project
  `config.json` when present.
- `--glossary PATH` - reviewed glossary JSON file; defaults to the configured
  path.
- `--json` - emit JSON instead of learner-facing text.
- `--level beginner|intermediate|advanced` - learner level for `lookup` and
  `feedback`.
- `--feedback-dir PATH` - local feedback directory for `feedback`.

## Sample data

`data/glossary/course_glossary.json` is a reviewed sample glossary for a course
called "Foundations of Computing". It contains:

`algorithm`, `program`, `variable`, `function`, `loop`, `debugging`, `array`,
`database`, `API`, `recursion`, `version control`, and `cache`.

Each term has:

- a stable term ID;
- reviewed definitions at all three learner levels;
- aliases for retrieval;
- a learning hint;
- at least one reviewed worked example with steps and a takeaway;
- related terms and common misconceptions;
- a review source.

The course metadata records the review status, reviewer, review date, glossary
version, and source. The sample validates with `0` critical issues and `0`
warnings.

### Glossary shape

```json
{
  "schema_version": "1.0",
  "course": {
    "course_id": "CS-FOUND-101",
    "title": "Foundations of Computing",
    "review_status": "reviewed",
    "reviewed_by": "Curriculum review panel",
    "reviewed_at": "2026-11-20",
    "version": "1.0.0",
    "source": "Reviewed course notes"
  },
  "terms": [
    {
      "term_id": "T001",
      "term": "algorithm",
      "aliases": ["procedure"],
      "definitions": {
        "beginner": "An algorithm is a finite set of clear steps. It solves a problem or completes a task.",
        "intermediate": "...",
        "advanced": "..."
      },
      "learning_hint": "Trace the steps with a small input before writing code.",
      "worked_examples": [
        {
          "title": "Sorting three numbers",
          "scenario": "Put 3, 1, and 2 in ascending order.",
          "steps": ["Compare and swap.", "Repeat.", "Check the result."],
          "takeaway": "The algorithm is the ordered method."
        }
      ],
      "related_terms": ["program", "function"],
      "common_misconceptions": ["An algorithm is not the same as code."],
      "source": "Course review panel, 2026-11-20"
    }
  ]
}
```

## Learner levels and readability

The configured levels are ordered from simplest to most detailed:

| Level | Maximum definition words | Maximum average sentence words |
| --- | ---: | ---: |
| `beginner` | 28 | 16 |
| `intermediate` | 45 | 22 |
| `advanced` | 70 | 30 |

The companion selects content with these rules:

- If a reviewed definition exists at the requested level and meets that level's
  readability rule, it is used exactly.
- If the requested level is missing, the tool may fall back only to a **simpler**
  reviewed level. It never jumps to a more complex level.
- If the requested definition is above the readability rule, a simpler reviewed
  definition that meets its own rule may be shown instead.
- If no available reviewed definition meets the rule, the reviewed text is shown
  unchanged with a warning. The tool does not rewrite, shorten, or generate a
  definition.
- If no reviewed definition at or below the requested level exists, the result
  is `definition_unavailable` with `definition: null`.

Readability is a deterministic heuristic based on word count, sentence count,
average sentence length, syllables, and Flesch metrics. It is a review aid, not
an automated editorial decision.

## Unknown-term policy

The main challenge is handled explicitly:

1. Normalize the learner input (case, spacing, hyphens, underscores, slashes,
   and surrounding punctuation).
2. Try an exact canonical term match, then a reviewed alias match.
3. If several entries match one alias, return `ambiguous` with candidates and no
   definition.
4. If nothing matches, return `not_found` with:
   - an explicit message;
   - deterministic spelling suggestions from the reviewed glossary only;
   - `definition: null`;
   - no generated study prompt or invented example.

The tool does not call a language model or any external service. A suggestion is
only a pointer to a reviewed term; it is not a definition.

## Worked examples

Worked examples are reviewed content, not generated content. `example TERM`
returns the reviewed steps and takeaway. If a reviewed term has no example, the
status is `examples_unavailable` and the message says that no example was
invented.

## Feedback privacy

Feedback is appended to `var/feedback/feedback.jsonl` (or the directory passed
with `--feedback-dir`) as one JSON object per line.

The record contains:

- a deterministic `feedback_id` derived from the record content and timestamp;
- the term and whether it was `found`, `not_found`, or `ambiguous`;
- the term ID when the term was found;
- the requested learner level and selected definition level/selection type;
- the rating and optional comment;
- course/glossary metadata;
- explicit privacy flags.

It does **not** contain the definition text. The test suite asserts that a
known definition phrase and a `"definition"` key do not appear in the stored
file. Feedback stays on the local machine; there is no upload, telemetry, or
network code. Comments are user-provided text, so reviewers should treat the
feedback file as learner data and avoid sharing it unnecessarily.

## Design decisions

- **Reviewed JSON as the source of truth.** The glossary is data, not model
  output. Review metadata is validated, and the tool refuses to present an
  unreviewed glossary as course vocabulary.
- **Rule-based retrieval.** Exact normalized matching plus aliases is
  predictable and testable. Spelling suggestions use `difflib` only to point at
  reviewed terms.
- **Readability changes selection, not text.** Simpler reviewed levels may be
  chosen, but definitions are never rewritten. This keeps the reviewed wording
  auditable.
- **Explicit failure states.** `not_found`, `ambiguous`, `definition_unavailable`,
  and `examples_unavailable` are normal results with stable fields, not silent
  fallbacks.
- **Prompt templates, not generation.** Study prompts frame reviewed content and
  explicitly instruct the learner not to add facts outside the glossary.
- **Privacy by minimization.** Feedback records only what is needed to review a
  lookup and rating. Definition text is omitted.
- **Standard library only.** The prototype has no dependency or network surface.

## Project layout

```text
07-Curriculum-Vocabulary-Companion/
  config.json                     # levels, readability rules, feedback limits
  vocab.py                        # convenience CLI entry point
  demo.py                         # deterministic demo generator
  data/glossary/course_glossary.json
  outputs/demo_transcript.md      # generated demo output
  src/
    cli.py                        # argparse commands and exit codes
    config.py                     # defaults, merging, validation, path resolution
    errors.py                     # stable machine-readable errors
    feedback.py                   # local JSONL capture and readback
    glossary.py                   # loading, normalization, validation
    prompts.py                    # unknown-term and study prompt templates
    readability.py                # deterministic readability metrics
    render.py                     # learner-facing text and JSON rendering
    retrieval.py                  # matching, level selection, examples
    text.py                       # term normalization and suggestions
    time_utils.py                 # UTC timestamps
  tests/                          # unittest suite and shared fixtures
  var/                            # local runtime feedback (Git-ignored)
```

## Testing

Run the full suite from the project root:

```powershell
python -B -X utf8 -m unittest discover -s tests
```

Current result: **194 tests pass**.

The suite covers configuration validation, term normalization, readability
metrics, glossary loading and review validation, exact and alias retrieval,
unknown and ambiguous terms, learner-level fallback, readability fallback and
warnings, worked-example availability, feedback validation and privacy, prompt
templates, rendering, CLI exit codes, and demo determinism.

## Demo

```powershell
python -B -X utf8 demo.py
```

This writes `outputs/demo_transcript.md`. The transcript is deterministic: it
uses a fixed feedback timestamp, reads only the reviewed sample glossary, and
stores feedback in a temporary local directory that is removed afterward. It
demonstrates the glossary, validation, definition retrieval at two levels,
worked examples, unknown-term handling, and feedback for both a known and an
unknown term.

## Security and privacy audit

The final implementation was checked for:

- no external APIs, network calls, telemetry, credentials, or secrets;
- no `eval`, `exec`, `subprocess`, shell execution, or unsafe deserialization;
- input length and control-character validation for feedback;
- JSON-only glossary and config parsing, with a glossary file-size limit;
- feedback stored only under a local directory, with no definition text;
- `var/` ignored by Git and no runtime feedback committed;
- stable non-zero exit codes for unknown terms and critical validation issues;
- no changes to Projects 1-6 or any B1-B9 folder.

## Limitations

- Retrieval is exact/alias based; there is no stemming, fuzzy term acceptance,
  semantic search, or multilingual glossary.
- Spelling suggestions are deterministic but only as good as the reviewed term
  list.
- Readability thresholds are heuristics and still require human review.
- The sample glossary is a demonstration, not an authoritative curriculum.
- Feedback uses simple append-only JSONL without multi-process locking or user
  authentication; it is intended for a single local learner or reviewer.
- The browser app is a single-user interface; there is no authentication, database or multi-user persistence.

## Status

Project 7 is complete and published at
[github.com/fatimamuhammadbashir/curriculum-vocabulary-companion](https://github.com/fatimamuhammadbashir/curriculum-vocabulary-companion).
