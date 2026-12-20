## ADDED Requirements

### Requirement: Approval timing from the history

The timeline SHALL compare each submitted receipt's time with the first primary approval recorded in `approval_history`, fall back to the date of `manuscript_approval` without a history, skip planned jobs, treat a receipt that records `approved_text_sha256` as made under an approval, and report receipts without a time as `undated_receipts`.

#### Scenario: Same-day call before the approval

- **WHEN** a receipt is created earlier on the day the text is approved
- **THEN** `renders_before_approval` lists it and an undated receipt is listed under `undated_receipts`

### Requirement: Stage artifacts and identity

The timeline SHALL include concepts, outline, setting research and an unversioned current reference file in its versions, list each board's style revisions, and suggest a split translation only when the other book also shares the cast, stored images or the scene shape (scene IDs with the same number of paragraphs).

#### Scenario: Unrelated books with S01-S06

- **WHEN** another book in another language shares only the scene IDs
- **THEN** it is not reported as a split translation
