## ADDED Requirements

### Requirement: Renders before approval signal

`retro.py timeline` SHALL report a `renders_before_approval` signal (stage `story`) that counts the render receipts created before the manuscript's `approved_on`, or every dated receipt when the book has no `manuscript_approval`.

#### Scenario: Book without approval

- **WHEN** `timeline` runs on the fixture book `trail-hike`, which has no `manuscript_approval`
- **THEN** `renders_before_approval` counts all 7 receipts

#### Scenario: Renders after approval

- **WHEN** the book's `manuscript_approval` is dated before every receipt
- **THEN** no `renders_before_approval` signal is reported

### Requirement: Failure patterns name the preventing rule

The retro format's known failure patterns SHALL name, for each pattern, the Kit rule or gate that prevents it, and SHALL include a franchise character requested by name (such as a Pokémon) that must become an original creature. The stage checklist SHALL read the brief check, the concepts and outline, the `checks/` reports and the manuscript approval of books made with the story pipeline.

#### Scenario: Franchise request in a retro

- **WHEN** a retro finds that a requested Pokémon was written into a story
- **THEN** the known failure patterns point it at the brief's Franchise requests and the story rules R15 and R16
