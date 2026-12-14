# .NET Testing Guidelines

Use these guidelines when assessing or creating tests. First inspect the repository and follow its established conventions unless there is a documented reason to change them.

## 1. Choose the correct test level

| Test level | What it verifies | Typical dependencies |
|---|---|---|
| Unit test | One component's logic and observable behaviour | Controlled or substituted collaborators |
| Integration test | Interaction between components or with infrastructure | Real database, filesystem, broker or service where required |
| API/functional test | End-to-end behaviour through an application boundary | Running application and configured dependencies |

Do not label a database-backed test as an isolated unit test.

## 2. Arrange, Act, Assert

Structure each test into:

1. **Arrange:** create inputs and required state.
2. **Act:** invoke the method or operation under test.
3. **Assert:** verify observable result, state change or interaction relevant to the component's responsibility.

Keep each test focused on one behaviour. Avoid large, unrelated assertion groups.

## 3. Test naming

Use the repository's existing convention. A useful pattern is:

`MethodName_StateUnderTest_ExpectedBehaviour`

Examples:

- `GetMarketData_WhenInstrumentIsUnknown_ReturnsNotFound`
- `CalculatePrice_WhenInputIsOutsideLimit_ThrowsValidationException`

Names should describe behaviour, not implementation trivia.

## 4. Scenario selection

For each requirement or meaningful branch, consider applicable cases:

- Valid and typical input
- Invalid input
- Null and empty values
- Minimum, maximum and boundary values
- Missing or duplicate records
- Optional fields present and absent
- Different business-rule combinations
- Dependency returns empty, fails or times out
- Exception translation and propagation
- Retry, fallback or timeout behaviour, if implemented

Do not create cases that are not supported by requirements or implementation evidence.

## 5. Assertions

Prefer assertions that verify the contract:

- Returned value and important fields
- HTTP status and response contract
- State changes or persisted result
- Correct error type and relevant error details
- Required collaborator interaction when that interaction is part of the unit's responsibility

Avoid assertions that merely repeat the implementation. Do not assert private implementation details unless there is a compelling reason.

A test that only verifies that a method did not throw is usually insufficient for business logic.

## 6. Test doubles and database access

Use a mock, stub or fake when it helps isolate the unit and the behaviour under test. Do not mock automatically.

Use a real database when the purpose is to validate SQL, ORM mapping, stored procedures, transactions, provider-specific behaviour or actual persistence. Such tests should be classified as integration tests and should have controlled setup and cleanup.

Do not use an in-memory substitute as proof that production SQL or database-provider behaviour works.

## 7. Test data

- Use small, explicit and readable test data.
- Keep test data relevant to the scenario.
- Avoid shared mutable state between tests.
- Make dates, time zones and culture explicit when they affect behaviour.
- Avoid production credentials and production data.
- Use deterministic identifiers where practical.
- Ensure cleanup even when a test fails.

## 8. Reliability and isolation

Tests should be repeatable and independent of execution order. Avoid dependence on developer-specific paths, local databases, shared mutable resources, current time, external networks or undeclared environment variables.

Where infrastructure is required, document prerequisites and provide a controlled test environment.

## 9. Async and exception tests

- Await asynchronous methods.
- Avoid `.Result` or `.Wait()` when they can cause blocking or deadlocks.
- Assert asynchronous exceptions using the framework's supported async assertion.
- Test cancellation and timeout behaviour only where the implementation supports it.

## 10. Coverage interpretation

Use line and branch coverage as signals to locate untested code. Review test assertions and requirement traceability before judging test quality. A covered line is not necessarily a meaningfully tested behaviour.

## 11. Framework and repository conventions

Detect whether the project uses NUnit, xUnit or MSTest. Reuse existing fixtures, setup patterns, assertion libraries, naming conventions and target frameworks. Do not introduce a new testing framework or package without approval.

## 12. Evidence and reporting

For each generated or assessed test, record the requirement/source reference, target class and method, scenario, expected behaviour and execution status. Distinguish:

- Generated but not executed
- Executed and passed
- Executed and failed
- Blocked by environment
- Not applicable

Never report a test as passing unless it was actually executed and passed.
