# Tasks

## 1. Vocabulary and format documentation

- [ ] 1.1 Add `story-workflow/references/genres.json` and `references/catalog.md` (fields, formats, rationale, genre table) and verify a test asserts the documented IDs equal the JSON IDs
- [ ] 1.2 Document the optional fields and the raster `cover` in `references/project.md` with an example manifest and verify the example passes the audit in a test

## 2. Audit validation

- [ ] 2.1 Validate `genre`, `age`, `language`, `summary` and `artifacts.cover` in `audit_project.py`, report a `catalog` section, exit non-zero on problems, and verify with tests for valid values, each malformed example in the spec, and a book without fields
- [ ] 2.2 Add `--require-catalog` and verify tests for a missing field with and without the flag
- [ ] 2.3 Describe the catalog check and the flag in `story-review/SKILL.md` and the README audit section

## 3. Workflow

- [ ] 3.1 Update `story-workflow/SKILL.md` to fill `genre`, `age`, `language` on creation and maintain `summary`, and verify the instructions reference `catalog.md`

## 4. Verification

- [ ] 4.1 Run `python3 -B -m unittest discover -s tests -v` and `openspec validate add-catalog-metadata --strict`; both pass

## Workflow follow-up

- Archive the change with `openspec archive add-catalog-metadata` after the PR is merged, and verify `openspec/specs/catalog-metadata/spec.md` exists.
