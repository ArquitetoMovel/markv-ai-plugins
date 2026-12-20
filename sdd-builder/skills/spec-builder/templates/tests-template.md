# Test Cases Template (`tests.md`)

Template for Step 4.3 of [SKILL.md](../SKILL.md). For `spec.md` and `plan.md`, use [references/feature-template.md](../references/feature-template.md).

## Rules

- Every acceptance criterion from PRD Section 9 for this feature maps to at least one test case. No orphan criteria.
- Every Cross-Feature Integration criterion referencing this feature maps to an integration test case.
- Every Error Handling scenario in the spec maps to a negative test case.
- Test case IDs are `TC01, TC02, ...`, zero-padded, sequential, unique within the feature.
- Cover happy path, boundary values and failure paths. A feature with only happy-path cases is incomplete.
- Describe behaviour, never implementation code. No code blocks with real test bodies — the test function name plus its assertions is enough.
- Omit the E2E section for features with no user-facing surface. Omit the "Out of automated scope" section when everything is automatable.

## Structure

````markdown
# Test Cases: F<ID> <Feature Name>

## Coverage summary

| Type | Cases | Target |
|---|---|---|
| Unit | N | 90% of business rules |
| Integration | N | every Consumes/Provides contract |
| E2E | N | main user flows |

## Traceability

| Acceptance criterion (PRD Section 9) | Test cases |
|---|---|
| User can register with valid email and password | TC01, TC02 |
| Login fails with generic error on wrong credentials | TC05 |

## Unit test cases

### TC01 — <short title>
- **Target:** `<module/function under test>`
- **Type:** unit
- **Preconditions:** <state required before running>
- **Steps:** <what the test does, 1-3 lines>
- **Expected result:** <observable outcome and assertions>
- **Covers:** <acceptance criterion or business rule>

## Integration test cases

### TC10 — <short title>
- **Target:** `<boundary being crossed, e.g. API → service → database>`
- **Type:** integration
- **Preconditions:** <fixtures, seeded data, running dependencies>
- **Steps:** <request or invocation performed>
- **Expected result:** <status, payload shape, persisted state>
- **Covers:** <cross-feature integration criterion>

## E2E test cases (when the feature has a user-facing flow)

### TC20 — <short title>
- **Target:** <user journey>
- **Type:** e2e
- **Preconditions:** <environment and authenticated state>
- **Steps:** <user actions in order>
- **Expected result:** <what the user sees and what changed in the system>
- **Covers:** <acceptance criterion>

## Out of automated scope

- <checks that must stay manual, and why>
````
