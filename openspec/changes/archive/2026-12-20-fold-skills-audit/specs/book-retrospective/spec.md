## ADDED Requirements

### Requirement: Reciprocal summary references

`retro.py check` SHALL fail when a finding or proposal has an empty ID, a finding's `proposals` is not a list, or a proposal a finding names does not name that finding back.

#### Scenario: One-way reference

- **WHEN** F2 names P2 but P2's findings do not include F2
- **THEN** `check` exits 1 with "F2: P2 does not name it back in its findings"
