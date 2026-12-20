## ADDED Requirements

### Requirement: Drift tests

CI SHALL fail when the story rules table and `story-rules.json` differ in order, ID, key, check, severity, condition or title, when a document names a rule ID that does not exist, when the documented paces or age bands differ from the code, when the brief format lists other fields than the check reads, or when the README's skill table differs from the plugin's skills.

#### Scenario: A rule edited in one place

- **WHEN** a pull request changes a rule's severity in the JSON only
- **THEN** the unit tests fail
