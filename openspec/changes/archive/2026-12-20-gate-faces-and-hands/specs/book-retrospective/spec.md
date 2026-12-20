## ADDED Requirements

### Requirement: Recurring owner complaints

`retro.py timeline` SHALL classify owner comments by theme (faces and hands, in English and Russian) into a `comment_themes` signal, and emit `recurring_complaint` when one theme appears in comments on two or more dates.

#### Scenario: Same face again after a fix

- **WHEN** the owner commented about the same face on 2026-12-10 and again on 2026-12-19
- **THEN** the timeline has a `recurring_complaint` signal for faces naming both dates

### Requirement: Faces and hands failure patterns

The retro format's known failure patterns SHALL include the same face returning after a fix pass and hands drawn wrong or mirrored, and SHALL name for the same face in every scene the non-neutral turnaround sheet as the only character input and the missing per-image review as the cause.

#### Scenario: Same face after a fix

- **WHEN** a retro finds a `recurring_complaint` about faces
- **THEN** the known failure patterns point it at the review record, the audit's `faces` section and the `--release` gate
