---
name: marketdata-unit-test-generation
description: Generate and improve automated tests for the Market Data API using its Wiki-derived business requirements, Kong configuration, scenarios, technical workflows, C# implementation and existing test conventions. Use when generating tests, mapping business rules to code, identifying scenario gaps or validating test coverage.
---

# Market Data API Unit Test Generation

## Objective

Generate meaningful, maintainable tests for the Market Data API. Tests must be driven by documented business expectations and verified against the actual implementation.

Use these sources together:

1. **Market Data reference documentation:** expected business behaviour, rules, scenarios, Kong configuration and technical workflows.
2. **Application source code:** actual classes, methods, dependencies, control flow and error handling.
3. **Existing test suite:** framework, conventions, fixtures, test data and assertion patterns.

Do not generate tests from method names alone. Do not treat source-code behaviour as proof that the behaviour is correct when it conflicts with documented requirements.

## Reference documentation

The user will add Wiki-derived Markdown files under this skill's `references/` directory. Discover and read the relevant files before designing tests. Likely reference topics include:

- API overview and scope
- Kong configuration and routing conditions
- Business rules and validations
- Business scenarios
- Technical workflow and sequence
- Error handling and response mapping
- Test data and domain terminology

Do not assume a particular reference filename exists. List or inspect the available reference files first. If a required topic is absent, report the gap and proceed only with clearly identified assumptions.

For each requirement used, record the source file and heading or other available locator. Preserve links or Wiki identifiers included in the reference content.

## Repository discovery

Inspect the repository to identify:

- Solution and project files
- Controllers and API entry points
- Service interfaces and implementations
- Repository interfaces and implementations
- EF/EF Core and ADO.NET components
- Models, DTOs, entities and validators
- Dependency-injection registrations
- Existing test projects and test framework
- Existing fixtures, builders, test data and assertion libraries
- Build, test and coverage configuration

Trace the real execution path for the requested behaviour. Do not assume a fixed sequence such as Controller → Repository → Service → Database; verify actual calls and dependencies from source code.

## Requirement-to-code traceability

For each relevant business rule or scenario:

1. Identify the Wiki-derived requirement and its source.
2. Identify the expected input, conditions and outcome.
3. Locate the implementing class and method.
4. Trace relevant branches and dependencies.
5. Determine the appropriate test level.
6. Define test cases and expected assertions.
7. Link each test case back to its requirement.

If documentation and implementation conflict, do not silently choose one. Report the conflict, show the evidence from both sources and request clarification where the expected behaviour cannot safely be inferred.

## Scenario design

Consider applicable:

- Happy-path scenarios
- Negative and validation scenarios
- Boundary values
- Null, missing and empty values
- Optional fields and combinations
- Business-rule variations
- Conditional branches
- Missing or duplicate data
- Dependency failures
- Database errors
- Exception mapping and propagation
- Kong routing or gateway behaviour

Important: Kong configuration may describe gateway-level behaviour that cannot be verified by an isolated C# unit test. Identify whether a requirement belongs to Kong configuration, API/controller behaviour, service logic or an end-to-end integration test. Do not claim a service unit test validates Kong itself.

Do not invent scenarios or expected outcomes that are not supported by documentation or approved clarification.

## Test-level selection

Choose the test level based on the behaviour being verified:

- **Unit test:** isolated controller/service/business component behaviour using controlled collaborators where appropriate.
- **Repository/database integration test:** actual EF/ADO.NET queries, mappings, stored procedures, transactions and persistence against a controlled database.
- **API or gateway integration test:** HTTP contract, middleware, Kong routing, authentication or gateway policies that require the running API/gateway.

Do not replace real database interactions with mocks when the requested test is intended to validate actual SQL or database behaviour. Conversely, do not make every service test depend on a live database if the service behaviour can be tested independently.

## Implementation rules

- Detect and use the existing test framework (NUnit, xUnit or MSTest).
- Follow existing project conventions and target framework.
- Reuse existing fixtures, builders and test utilities where appropriate.
- Use Arrange, Act, Assert.
- Use descriptive behaviour-based test names.
- Assert observable outcomes and relevant interactions.
- Keep tests independent, deterministic and maintainable.
- Avoid unnecessary packages and framework changes.
- Do not modify production code unless explicitly asked.
- Do not overwrite or delete existing tests without approval.
- Do not create duplicate tests merely to increase coverage.

## Execution and validation

After creating tests, where permitted:

1. Build the relevant test project.
2. Run the targeted tests.
3. Inspect failures and correct generated tests when appropriate.
4. Run the broader relevant test suite if feasible.
5. Generate coverage using the repository's existing tooling.
6. Verify report compatibility with the existing SonarQube pipeline.

If database access or another dependency is unavailable, report the exact blocker. Do not convert an unexecuted test into a passing result. Distinguish generated, executed-passed, executed-failed and blocked tests.

## Deliverables

Produce:

1. **Requirement-to-code traceability:** requirement source, rule/scenario, class and method.
2. **Scenario matrix:** scenario ID, preconditions, input, expected outcome and test level.
3. **Test implementation:** test file and test method names.
4. **Execution summary:** command/environment, passed, failed, skipped and blocked.
5. **Coverage observations:** available line/branch data and remaining gaps.
6. **Open questions and conflicts:** missing documentation, ambiguous rules or differences between Wiki and implementation.

Use `templates/test-scenario-template.md` as the structure for the scenario matrix when available.

## Mandatory constraints

- Business documentation defines intended behaviour; source code shows current implementation.
- Existing tests define repository conventions, not necessarily complete business coverage.
- Never invent a business rule, expected result, test execution result or coverage value.
- Never claim Kong behaviour is validated by a C# unit test unless the test actually exercises the gateway.
- Never confuse unit and integration testing.
- Do not assume every layer requires a separate test for every method.
- Prioritize meaningful business-risk coverage over raw test count or coverage percentage.
- Clearly disclose assumptions, conflicts and environmental limitations.

## Completion criteria

A task is complete when relevant references and source code have been inspected, requirements are mapped to implementation, scenarios are designed, appropriate tests are created, execution status is accurately reported, and unresolved gaps are documented.
