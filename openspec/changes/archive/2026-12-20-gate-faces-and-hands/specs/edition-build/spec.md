## MODIFIED Requirements

### Requirement: One release check

`audit_project.py --release` SHALL require the approvals, the catalog, the scene emotions, passing image reviews with no face repeated across scenes, a verified illustration for every scene, current editions and a folder named by the project ID. `build_edition.py --release` SHALL run the same check and write nothing while it fails. The procedure SHALL be documented once and linked from the workflow, review and Studio skills.

#### Scenario: No approval

- **WHEN** `build_edition.py --release` runs on a book whose text is not approved
- **THEN** it exits 1 with the problems and no output is written

#### Scenario: Unreviewed images

- **WHEN** `build_edition.py --release` runs on a book whose selected S06 image has no review record
- **THEN** it exits 1 naming `review: S06` and no output is written
