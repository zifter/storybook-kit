# Changelog

All notable changes to Storybook Kit. Versions follow [Semantic Versioning](https://semver.org/):
a new optional flag, manifest field or output field is a minor release; removing or
renaming a skill, a script under `plugins/storybook-kit/skills/*/scripts/`, a flag or an
output field is a major release. Each release is tagged `vX.Y.Z`.

## [Unreleased]

## [0.12.0] - 2026-12-20

A book with the same face repeated across scenes, or with mirrored or wrong hands, can
no longer pass the Kit's gates. Every check of a drawn image used to be an instruction
to the agent that drew it; the gates only read spec text and file hashes. This release
adds a per-image review record written by another session, puts faces, hands, emotions
and that review in `--release`, keeps the turnaround sheet's face out of the scenes,
and teaches the retrospective to notice a complaint that comes back.

### Added

- `story-review/scripts/review_record.py`: the fresh-eyes review record
  `renders/<job>/attempts/vNN.review.json` (format in `project.md`, Review records).
  `start` writes the blind record (faces and hands to describe, no plan), `compare`
  adds the planned emotions and every line of `checks.json` once the blind pass is
  done, `check` verifies every selected scene image.
- `audit_project.py --require-review` and the `review` and `faces` sections: they fail
  when a selected scene image has no review record, the record names other image bytes,
  the reviewer session equals the generator session (or the generator session is
  unknown), a visible character has no `faces` entry, a hands entry shows a defect
  (finger count, mirrored copy, unclear left/right, palm side), a check has no verdict,
  or a `fail`, a face that misses the plan or a reviewer-named repeated face has no
  owner override; and when one character's observed brows, gaze and mouth repeat in
  more than three scenes (or three or more over 30% of their scenes).
- Receipts record `generator_session` (`generate.py` and `record_attempt.py`
  `--session`, or `$STORYBOOK_SESSION`).
- `compose_prompt.py` attaches each visible character's expression sheet
  (`<character>-expressions`, input role `expressions`) with "use only the row
  labelled `<emotion>`", tells the generator to match the turnaround sheet's face
  shape, hair, proportions and clothing but not its expression or head tilt, moves the
  `Emotion:` lines into a `FACES AND BODY` block after the characters, and adds a
  distinct-left-and-right-hands line and a `hands` check for every character whose
  hands the spec puts to work (English and Russian verbs). `checks.json` gains `hands`
  and `people` (character, emotion, hands).
- `approval.py record --cast --neutral-confirmed`: the owner's confirmation that the
  turnaround faces are neutral, stored as `neutral_faces_confirmed`; `study_job.py
  --kind character` asks for a neutral face in the sheet's prompt.
- Expression families (`story-write/references/expression-families.json`): the
  audit's `emotions` section counts puzzled, curious, thinking and wondering as one face.
- `retro.py timeline` signals `comment_themes` (owner comments about faces or hands)
  and `recurring_complaint` (one theme on two or more dates); the retro format gains
  "Same face returns after a fix pass" and "Hands drawn wrong or mirrored".
- A synthetic fixture `tests/fixtures/same-face-book` (placeholder images, no real
  people) that the v0.11.0 audit passes and v0.12.0 fails, with its control variant.

### Changed

- **`audit_project.py --release` and `build_edition.py --release` now include
  `--require-emotions` and `--require-review`.** A book without passing review records
  for its selected illustrations no longer passes the release check; review the images
  (`story-review`, Fresh-eyes review) before the next release build.
- **`approval.py record --cast` needs `--neutral-confirmed`,** and a cast approval
  recorded without it is `unconfirmed`: `approval.py check --cast` exits 1 until the
  owner confirms the neutral faces and the cast is recorded again.
- The `emotions` section: a Must not show bullet must name the character and its
  default or turnaround face (any sentence with "expression" no longer counts); one
  expression family may fill at most 40% of a character's scene emotions (half of the
  book's), and at most three of a character's scenes in a row.
- `story-review`: verdicts go in the review record, `review.md` is only a summary; a
  new Fresh-eyes review section with the blind-first procedure and the faces and hands
  checklist. `story-artbook`: neutral turnaround faces and the owner's confirmation.
  `release.md` lists emotions and review.

### Unchanged

- Books without review records, `generator_session` or `neutral_faces_confirmed` stay
  valid manifests (`schema_version` 1); the default audit only warns about them. Only
  `--release`, `--require-review` and `approval.py check --cast` are stricter.

## [0.11.0] - 2026-12-20

The deferred findings of the v0.8.0 skills audit (the illustration chain, the release
check and Studio's P1s, and the P2/P3 follow-ups listed in 0.9.0), and the two items
left from the Studio UX audit (sized image previews and a screen-reader pass).

### Added

- `study_job.py` plans the art book's own images before any scene: style options
  (without a chosen style), turnaround and expression sheets, the line-up, place and
  prop cards and the cover, each frozen in `artbook/studies/<id>/attempts/vNN/`.
  `study_job.py <book> --next` lists the bootstrap steps and the first missing one,
  and exits 1 while one is missing (F25).
- One schema for the art-book board and the character register
  (`story-render/scripts/board_schema.py`), used by the audit, the prompt composer, the
  study planner and Studio. Cards may be `place` and `prop` (the world register's
  references); a state's `description` is optional (F23).
- `compose_prompt.py --candidate <name>` composes another candidate of a scene as a
  separate job, and `--scope` keeps only the jobs composed now (the rest move to
  `retired`) (F26).
- `generate.py` resolves the backend's effective settings (model, size, quality,
  command) before planning, shows them in the dry run and records them in each receipt
  as `effective`; a matching result from another backend is `other_backend`, run only
  with `--rerun-other-backend`. `plan_renders.py --backend` reports the same (F27).
- `record_attempt.py --begin` opens a `requested` receipt before a host call and
  prints the prompt and inputs; `--receipt vNN` finishes that receipt; `--not-sent`
  records references the tool could not attach (the result is then not reused) (F30).
- `audit_project.py --release` and `build_edition.py --release`: one release check
  for every deliverable (approvals, catalog, primary language, aligned scenes, a
  verified illustration per scene, current editions, compatibility), documented once
  in `story-workflow/references/release.md` and linked from the workflow, review and
  Studio skills (F32).
- Rule profiles in `story-rules.json` and the brief's optional `Profile` field
  (`narrative`, `lyrical`, `explanatory`, `memoir`): the listed story-craft rules
  become advice (`advisory` in the report, `advisory_failed` in the score) (F16).
- The report's `age` (value, source and conflicts between the brief and the catalog)
  and `profile` (F18).
- `approval_history` in `project.json`: every manuscript and cast approval with its
  recorded time. Receipts record `approved_text_sha256` and `checks_sha256` (F38).
- Studio: sized image previews (`/storybook/<book>/preview/<width>/<path>`, Pillow,
  cached outside the book), editable list fields of the brief, a note of what an edit
  makes out of date, a *Draft preview* for a separate preview, place and prop sections
  on the art book, and a screen-reader pass checked on every fixture page.

### Changed

- A composition folder is reused only when all its files (prompt, checks, style, a
  copy of the spec, the ordered inputs with hashes) are identical; otherwise a new
  `vNN` is written and an existing folder is never rewritten (F26).
- `compose_prompt.py` checks a spec's `## Anchor` against the approved scene, names
  the sections it does not read, keeps non-bullet criteria, describes a state without
  a `prompt` by its `description`, and stops when a world subject is visible where it
  does not exist (F24).
- Images are stored with the suffix of their real format (PNG, JPEG or WebP, read from
  the bytes). An output that is not a complete image resolves its receipt as `failed`,
  keeps the bytes as `vNN.output`, and the rest of the batch still runs (F29).
- `build_edition.py` checks every selected image's bytes and, when the inventory names
  a receipt, that the image is that receipt's succeeded result; `--preview` leaves such
  an image out with a note. A single-language build of a translation stops when its
  scenes differ from the primary's. The default reader wraps its metadata in `<head>`
  and sets `lang` (F31, F32, F34).
- The audit checks that the cover is a readable image, that summaries are plain text,
  that a translation's `edition.json` names files that exist, and that a translated
  book has a primary `language` equal to the brief's first language; a
  `compatibility` section warns when the folder name differs from the project ID or the
  contact sheet is a JPEG (F17, F31, F33, F35).
- Studio reads one edition family: with `artifacts.edition`, every language reads
  that build (F34). The title editor is labelled as the catalog title (F33).
- `Text: supplied` makes the fields that describe an existing story optional and the
  story-craft rules advisory; `Text: adapted` needs no concepts and checks an outline
  only when there is one (F09).
- `Read-aloud time` distinguishes a ceiling (`up to 3 minutes`), a range and an
  approximate time; translation ratios and sentence averages compare unrounded values
  (F19).
- Chinese and Japanese sentence ends are recognised; for languages written without
  spaces, R02, R03, R11 and R25 take the reviewer's verdict on a timed reading. A
  refrain must span two scenes, also in a one-scene book (F20).
- The retrospective compares receipt times with the first recorded approval, reports
  `undated_receipts`, includes concepts, outline, setting and an unversioned
  `references/index.md`, lists style revisions, and calls another book a split
  translation only when it also shares the cast, images or scene shape (F38).
- Every SKILL.md starts with *At a glance* (needs, stop conditions, outputs); the
  workflow has a table of resume decisions; story-plan says how an explicit delegation
  meets the choice requirement (F37).

### Unchanged

- `schema_version` 1, script paths and existing flags and output fields. New manifest
  fields (`approval_history`) and receipt fields are optional; older books and receipts
  stay valid, and a receipt without `effective` matches by its backend name.
- The default audit's exit code, except for broken data it now detects: a cover that is
  not a readable image, a summary with markup, a translated book without its primary
  language, or a translation edition that names missing files. The board and register
  schema is enforced under `--require-references`, and the rest under `--release`.

## [0.10.0] - 2026-12-20

Storybook Studio fixes from a UX audit of two real books: Studio now says which version
is on screen and whether it is safe to use for the next step.

### Added

- Book overview with decisions and evidence: the stage and next step
  (`story_check.py status`), the brief, the owner's text approval and self-check per
  language (including languages the brief asks for that have no translation), whether
  each built edition has the same words as the current manuscript, the cast approval,
  turnaround and expression sheets and the height line-up, the chosen style, and the
  project audit next to the publishing check (`--require-approval`), with dates and
  loading, error and retry states. Unknown, missing, stale and invalid look different.
  The same data as JSON at `/storybook/<book>/api/review` and `/api/audit`.
- "Current manuscript" and "Built edition" labels with file, language, approval and
  source version; "N scenes differ" links when they disagree.
- Versions and changes per language (`/storybook/<book>/versions`): current, approved
  and built markers, earlier versions read-only with a label, and a scene-by-scene
  word diff of any two versions or of a version and the built edition.
- A standalone page for the built edition (*Open separately*) whose separate image
  files load through Studio, so external-assets editions show every image; language
  links inside an edition stay in Studio.
- A receipt page per render attempt (`/scenes/<S01>/attempts/<v02>`) with status,
  times, inputs, checks and the full record, linked from every attempt card.
- Scene comparison: the spec stays in view next to a strip of every attempt and two
  equal images (the selected one first, any two by `?a=&b=`), previous and next scene,
  counts that separate images from failures, and a named selected image that has no
  matching receipt.
- Cast page: turnaround sheets, expression sheets (`<character>-expressions`) and the
  height line-up (`lineup`; legacy `family-height` and `scale`) together, each with its
  place in the cast approval and review notes from earlier board versions.
- `build_edition.py --external-assets` records `source` (the manuscript and the
  `text_sha256` of its words) in `edition.json`.
- `tests/studio/fixture_library.py`, a synthetic library for Studio tests and
  screenshots, and tests that follow every generated link.

### Changed

- Library cards say "Edition available" or "No edition yet" and the next step,
  and list every language.
- Navigation names: Cast, Current manuscript, Versions and changes, Character studies,
  Scene studies, Render variants, Built edition, Contact sheet.
- Comment drafts are kept in the browser per target until saved, validation clears
  once corrected, statuses sit next to their control, and failed loads offer Retry.
  Select reads "Select S01 v02 for the next build" and says editions already built
  stay unchanged. The paragraph editor reads "Save as new version", names the new
  file and says when the change leaves the text unapproved.
- The language and the scene in view carry over between the manuscript, the built
  edition, the overview and the versions page; the primary manuscript declares its
  language.
- Raw HTML files may load images from the same book (`img-src 'self' data:`, still
  sandboxed without scripts), so a contact sheet saved as one image displays.
- The contact sheet view shows the selected scenes in reading order and a single-image
  sheet as a whole, and names a missing image or an unreadable sheet.
- Page requests that fail get an error page with a way back; API errors stay JSON.
  The skip link goes to the book content; focus outlines and field borders are
  stronger; a document title in an edition without `<head>` is no longer shown twice.

### Unchanged

- The book format (`schema_version` 1), every file Studio writes and its formats,
  script paths and flags; `edition.json` only gains the optional `source` field.
- Studio still listens on 127.0.0.1 only.

## [0.9.0] - 2026-12-20

Fixes from dogfooding the v0.8.0 story pipeline on a real family book.

### Added

- Brief fields **Cast** (everyone in the story; "maybe" is not an answer) and
  **Likeness** (`generic`, or `from photos: <who>; photos: <where the owner keeps
  them>`), both required, and the optional **Read-aloud pace** (words per minute
  measured with the owner). `story-brief` asks who is in the story, whether anyone is
  drawn from photos (kept outside the book and any repository), the relative heights,
  the primary language, each name's form per language, and which real place exactly.
- Cast turnarounds and line-up in `story-artbook`: a turnaround sheet per character
  (front, three-quarter left and right, profile, back, face close-up), a height
  line-up made from them, and the owner's approval before any scene:
  `approval.py record --cast` writes `cast_approval` (image hashes of the board's
  character cards and its `lineup` card); `approval.py check --cast` is the gate that
  `story-render` and `story-imagegen` run before the first scene.
- Character emotions: `story-artbook` adds an expression sheet per main character
  (eight to ten labelled emotions, on-model; a `character` card
  `<character>-expressions`, warned about by `record --cast` when missing);
  `story-write` scene specs give every visible character an
  `Emotion: <name> — <emotion>; <body language>` line in Must show, taken from the
  text, and rule out the default sheet expression in Must not show. The audit's new
  `emotions` section warns on a missing emotion or body language, a missing Must not
  show for the default expression, and one expression in more than half of a
  character's or the book's scenes; `--require-emotions` makes these problems.
  `story-review` checks each image's emotion against its spec.
- Story rules R24 `cast` (judged, must: the text matches the brief's Cast) and R25
  `length-target` (auto, should: the word count is within the target range).
- Owner overrides: `"overrides": {"R25": {"by": "owner", "note": "..."}}` in the review
  file marks a measured rule `override`; the report lists it in
  `score.overridden`, the approval copies it to `manuscript_approval.overrides`.
- `story_check.py setting` (sections, sources, `Not here` of the setting research)
  and `story_check.py status` (the stage each book has reached, the next step, and
  whether it is a book made before the story pipeline).
- Report fields `text_sha256` (the hash the approval records), `review_problems` and
  `score.overridden`; brief fields `warnings`, `paces`, `likeness` and
  `targets.<lang>.limit`; outline field `cover`; statistic `calls`.
- `retro.py timeline`: `related_books` and the `related_book` signal (books in the
  library sharing the reader, the real place or title words, such as an abandoned
  first attempt), and `version:*` events from the modification times of brief,
  manuscript and scene-spec versions. `retro.py check --book`.
- The audit's `approval` section warns on an approval over failed rules or owner
  overrides, on render receipts older than the approval, and on a stale cast
  approval (`approval.cast`); none of these changes its exit code.
- `story-workflow`: a route for books made before the story pipeline and one for
  changing the cast or likeness of real people.
- Every script entry point (and `studio.py`) stops with a clear message on Python
  older than 3.11 instead of a traceback; CI runs them on Python 3.9 to check it.

- Fixes from an independent audit of v0.8.0 (its P1 findings on the story stages and
  gates; the illustration-chain and Studio findings follow after Studio 0.10.0):
  - One strict scene grammar (`## S01 | Heading | Image description`, unique, with
    text, no other heading inside the scenes) for R19, the translation check and
    `build_edition.py`, with line numbers; HTML comments never reach an edition.
  - Report `prerequisites` (a confirmed brief the pointer resolves to, the setting
    research, a concept with `## Choice`, an outline with the same scenes in order;
    `Text: supplied` needs only the brief) and `inputs` (hashes of the manuscript,
    brief, outline, setting, concepts, review and rules). A report whose inputs
    changed is stale for the approval and the audit.
  - `audit_project.py --require-approval` needs a current passing check for every
    approved text, and fails on a translation language the confirmed brief asks for
    without a text (brief field `Deferred languages` to defer one).
    `approval.py check` without `--primary` and `--language` include those languages;
    the illustration gates run it.
  - Translation approvals record `source_text_sha256` and go stale when the primary's
    words change. The translation check requires a bilingual review file
    (`checks/manuscript-vNN.<lang>.review.json`: meaning, facts, names, boundaries,
    rhythm, landing), a name form for every name the primary uses, translated
    headings and image descriptions, and text in every scene. A failed check report
    can be rewritten.
  - Brief fields `Conditions` (owner-confirmed rule conditions), `Text` (`new`,
    `supplied`, `adapted`) and `Deferred languages`; a photo Likeness also records
    `consent:` and `backends:`; a retelling needs its source; an open optional field
    and a franchise substitute without the owner's agreement fail.
  - Story rule R26 `boundaries` (judged, must): the brief's Avoid list holds in the
    text and image descriptions. R21 fails when a name from the brief is missing from
    the text.
  - `audit_project.py --require-references` also fails on a manuscript link to a
    missing character card, a register scene with no cast and no `reason`, and a
    missing world register (graph fields `broken_character_links`,
    `scenes_without_cast`).
  - `generate.py --retry` never reruns a `reconcile` job;
    `record_attempt.py --reconciled "<what was checked>"` resolves it first.
  - `approval.py record --expect <text_sha256>` refuses words the owner did not see;
    `--by` defaults to `owner`; dates must be real.
  - Drift tests: the rules table against `story-rules.json` row by row, rule IDs in
    the docs, paces and age bands against the code, the brief format against the
    fields the check reads, and the README's skill list against the plugin.

### Changed

- R02 `length` fails only when the word count is more than 20% outside the target
  range, and its note says by how much (`over by 24 words (about 0.2 min)`); R25 holds
  the exact range as a `should`. The translation check and the outline budget use the
  same margin (a warning inside it, a problem beyond it).
- Read-aloud paces recalibrated for a parent reading to a child of about five:
  `ru`/`uk`/`be`/`pl`/`cs` 105, `en`/`fr`/`it`/`pt` 130, `es` 135, `de` 115, other 120
  words per minute (from 90-115). An owner-approved 5-10 minute Russian bedtime text
  of about 1,070 words no longer fails a `must` rule.
- R21 `names` checks the brief's names and the character register's names and
  aliases, fails on a name that recurs inside sentences in two scenes but is in
  neither (a creature invented while planning), and catches a rare spelling of such
  a name. A look-alike that only opens a sentence once ("Dead end?" next to `Dad`)
  is reported as a possible variant, not a failure, here and in the translation
  check.
- R11 accepts a short call or sound the child can join in (a 1-3 word sentence in 3+
  scenes) as a refrain. R12 also covers unsafe behaviour a child might copy.
- Brief check: numbered open questions count, `## Open questions` is required once
  confirmed, a bare `2-3` is minutes, zero minutes, a non-positive `--wpm` and a
  repeated language are rejected, and "ask before choosing a style" is an answer.
- Brief check: `5-10 минут` and decimal minutes are read; `на ночь`, `сон` and
  `засыпать` apply bedtime; a negated word ("not a lullaby") applies nothing; `none
  (comment)`, `None.` and `нет, ...` are none; the youngest age in Reader is used;
  "later", "уточню" and similar are open answers; `confirmed` needs a valid date; a
  Style reference of "agent's choice" needs the owner's words.
- `story_check.py report --write` replaces the report when the manuscript bytes are
  unchanged (only verdicts or overrides changed); it still refuses for a changed
  text. The review file must name its manuscript; a verdict without a note, a bare
  boolean or an unknown rule is listed in `review_problems` and stays unscored.
- The outline accepts a `Cover` row (not counted in the budget) and names a bad row
  by number instead of printing it.
- `retro.py timeline` reports an audit that could not run (an old Python, a crash) as
  `ran: false` with an `error`, not as a failed audit of the book. `retro.py check`
  fails when an evidence path does not exist in the book or a proposal's file does
  not exist in the Kit (unless `"new_file": true`).
- `story-plan` puts every invented name into a new brief version; `story-write` takes
  the reader, length and cast from the brief instead of inferring them;
  `story-research` identifies the place first when several share its name;
  `story-translate` says which `vNN` a translation takes; `story-approve` explains
  that `--require-approval` fails until translations are approved.
- The Kit's examples and fixtures use invented places (Cape Lumen) instead of a real
  trail placed in the wrong region; `story-retro` lists the likeness-after-renders,
  same-face-in-every-scene and abandoned-first-attempt patterns and warns that saved timelines can hold
  private names. README pin examples use v0.9.0.

### Unchanged

- An approval without a current passing check, or a requested language without a
  translation, now fails `--require-approval`; run the reports (and
  `story_check.py translation --write` with its bilingual review) before publishing.
  `--require-references` is stricter as listed above. The default audit's exit code
  is unchanged.
- Script paths, flags and existing output fields; `schema_version` 1 of
  `project.json`, check reports and retro summaries. `cast_approval` and
  `manuscript_approval.overrides` are optional; books without them stay valid, and
  the audit's exit code for existing books is the same.
- A brief confirmed with v0.8.0 now fails `story_check.py brief` until a new version
  records Cast and Likeness: that question is the point of this release. Existing
  check reports and approvals are not affected.

## [0.8.0] - 2026-12-20

### Added

- A story pipeline from an idea to an approved manuscript, with five new skills:
  `story-brief` (ask and confirm the reader, occasion, read-aloud time, genre, plot
  type, real places and people, companions, franchise requests, tone, things to
  avoid, languages, names and style source; `brief/vNN.md`), `story-research`
  (facts of a real place in `references/setting-vNN.md`), `story-plan` (two or three
  concepts for the owner to choose, then a beat sheet with pages and word budget),
  `story-approve` (show the full text and record the owner's approval; illustration
  stages wait for it) and `story-translate` (translations of the same book, checked).
- Story rules `story-write/references/story-rules.md` and `story-rules.json`: 23
  checkable rules (brief match, length, sentence length, vocabulary, desire,
  obstacle, active hero, progress beats, read-aloud rhythm, dialogue, refrain,
  safety, kind resolution, calm landing, originality, original creature for a
  franchise request, public domain, real setting, scene headings, visible action,
  names, facts, scene budget).
- `story-write/scripts/story_check.py` (stdlib): `brief`, `target` (read-aloud
  minutes to words per language), `stats`, `outline`, `report` (scored rules
  checklist with word count and read-aloud minutes; `--write` records
  `checks/manuscript-vNN.json` and `.md`) and `translation` (scenes, word count,
  read-aloud ratio, names and rhythm of a translation).
- `story-approve/scripts/approval.py`: `record` writes `manuscript_approval` (path,
  SHA-256 of the read-aloud words, date) to `project.json` or a translation entry;
  `check [--primary]` exits 1 unless the texts are approved and unchanged.
- `audit_project.py`: an `approval` section in the report and `--require-approval`.
  A stale or malformed approval is a problem; a missing one is a warning when
  render receipts exist and a problem only with `--require-approval`.
- `retro.py timeline`: the signal `renders_before_approval`.
- A synthetic fixture `tests/fixtures/story/` and `tests/test_story.py`.

### Changed

- `story-workflow` runs brief, research, plan, write with self-review, approval and
  translation before any illustration stage. `story-write` drafts from the beat sheet
  and self-reviews; scene anchoring moves after approval. `story-references`,
  `story-artbook`, `story-render` and `story-imagegen` check the approval first, and
  the art book waits for the owner's style choice.
- `story-retro`'s stage checklist and known failure patterns point at the new rules
  and add the franchise-creature lesson.

### Unchanged

- Existing books stay valid: `manuscript_approval` and the new artifact keys are
  optional, `schema_version` stays 1, and the audit's exit code for a book without
  an approval is the same unless `--require-approval` is given.

## [0.7.0] - 2026-12-20

### Added

- `story-retro` skill: a retrospective of a finished or abandoned book. It finds
  process problems by stage (intake, story, references, style, characters, image
  generation, audit and build, translation), each with evidence paths, root cause and
  cost, and proposes concrete changes to named skill files without applying them.
  It writes `library/<id>/retro/<date>.md` and a summary `retro/<date>.json`.
- `story-retro/scripts/retro.py`: `timeline <book> [--notes FILE] [--no-audit]
  [--output FILE]` collects versions, style choices, render receipts and selections,
  comments, the audit and look-alike books in other languages into JSON with per-stage
  signals (read-only); `check <summary.json>` validates a summary; `aggregate <library>`
  totals retros by stage and by skill.
- A worked example and a synthetic test fixture with five lessons from earlier books.
- README section "Book retrospective".

## [0.6.0] - 2026-12-17

### Added

- Storybook Studio in `plugins/storybook-kit/studio/`: a local web app (127.0.0.1 only)
  over a library of books. Start it with
  `uv run plugins/storybook-kit/studio/studio.py --library <dir>` (default `./library`);
  dependencies are pinned in the script and `studio.py.lock`. It shows the library, each
  book's sections, text with comments and paragraph edits saved as new versions, the
  art-book board with style selection and comments, characters and the HTML editions.
- Render variants in Studio: per scene, every recorded receipt with its image, status,
  style, inputs and prompt, next to the scene spec and the selected image. Selecting a
  variant writes `selected: {image, attempt}` to the render inventory (creating
  `artbook/render-inventory.json` if the book has none), which `build_edition.py` uses;
  a comment on a variant goes to `studio/comments.json` with the receipt as `artifact`.
- Language switch in Studio's manuscript and reading views for books with
  `translations`; editing a translation saves `vNN.<lang>.md` and updates its entry.
- `story-studio` skill, so an agent can start Studio when asked to "open Studio".
- CI job running the Studio server tests on Python 3.11 with the locked dependencies.

## [0.5.0] - 2026-12-17

### Added

- `audit_project.py --quiet` (`-q`) for scripts that call the audit, such as ya-place's
  `npm run book:import`: it prints one line `audit passed: 0 problems` or
  `audit failed: N problems`, then one `<section>: <problem>` line per problem.
  `--json` names the full JSON report, which stays the default; the two are mutually
  exclusive. The exit code is the same in both modes, and without a flag the output is
  unchanged, so Libra's pinned `--require-catalog` run keeps working.

## [0.4.0] - 2026-12-17

### Added

- Claude Code plugin: `.claude-plugin/marketplace.json` and
  `plugins/storybook-kit/.claude-plugin/plugin.json`. Install with
  `/plugin marketplace add zifter/storybook-kit` and
  `/plugin install storybook-kit@storybook-kit`.
- MIT license, declared in both plugin manifests.
- `CHANGELOG.md`, release tags `vX.Y.Z` and README sections on pinning a version and
  on using the Kit from another project.
- GitHub Actions: unit tests on Python 3.11, `openspec validate --all --strict`,
  plugin manifest validation and a gitleaks secret scan.

### Changed

- Skills name their scripts as `<skill-dir>/scripts/...` (the folder holding the
  SKILL.md), so they work from a host's plugin cache with any working directory.
  Script paths, arguments and outputs are unchanged.

## [0.3.0]

Last version before release tags; pinned by commit (for example by Libra).

- Codex plugin with the seven `story-*` skills, the book format (`project.json`,
  `schema_version` 1), catalog metadata, translations, and the self-contained and
  `--external-assets` edition builds.

[Unreleased]: https://github.com/zifter/storybook-kit/compare/v0.10.0...HEAD
[0.10.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.10.0
[0.9.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.9.0
[0.8.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.8.0
[0.7.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.7.0
[0.6.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.6.0
[0.5.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.5.0
[0.4.0]: https://github.com/zifter/storybook-kit/releases/tag/v0.4.0
