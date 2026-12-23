# Rule files

Draft these three files from the knowledge files and the code. Add a project rule only when you can point to the code or page it comes from.

## .github/copilot-instructions.md
Keep it under one page: what the application is, its main flow, which knowledge file to read for what, and these lines:
- If docs and code differ, follow the code and say so.
- `docs/confluence-export/` is raw and may be out of date. Do not use it for coding.

## .github/instructions/dev.instructions.md
Front matter: `name`, `description`, and `applyTo` matching this repository's source files.

Baseline rules:
- Read the related knowledge files before changing code.
- Follow the closest existing code for structure, naming, logging and errors.
- Never guess a table, column, route, header or field name. Take table and column names from docs/knowledge/database/, or ask.
- Validate inputs and pass values to queries as parameters.
- If an access check fails or errors, return no data.
- Never log secrets or personal data.
- Do not add packages without asking.
- Change only what the story needs, and update docs/knowledge when behaviour changes.

Then add a "Project rules" section: authentication, authorization, headers, data access and anything else specific to this application.

## .github/instructions/unit-test.instructions.md
Front matter: `name`, `description`, and `applyTo` matching this repository's test files.

Baseline rules:
- Use the test framework, mocking library and naming already in the repository.
- Arrange, act, assert. One behaviour per test.
- Mock external services, the database and the clock.
- Cover success, invalid input, not found, access denied, a failing or slow dependency, and boundary values.
- Take expected results from the story and docs/knowledge, not from what the code returns today. If they conflict, ask.
- Never weaken, skip or delete a test to make it pass.
- Run the tests and report the real result.

Then add a "Project cases" section: one line for each case this application needs, such as each caller type or access rule.
