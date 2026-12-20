## ADDED Requirements

### Requirement: Studio image dependency

Studio's pinned dependencies SHALL include Pillow for image previews, locked in `studio.py.lock`, and the CI Studio job SHALL install them from the lock.

#### Scenario: Locked Pillow

- **WHEN** the distribution tests read the Studio header and the lock
- **THEN** every pinned dependency, Pillow included, is in the lock at the same version
