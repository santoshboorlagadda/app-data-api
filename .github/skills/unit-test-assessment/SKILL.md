---
name: unit-test-assessment
description: Assess .NET application unit testing quality, coverage, test effectiveness, architecture-layer coverage, and CI/CD integration. Use when evaluating existing test suites, identifying missing test scenarios, reviewing test quality, or generating unit testing improvement recommendations.
---

# Unit Test Assessment

## Objective

Perform an evidence-based assessment of automated testing practices across a .NET application. Determine whether critical functionality is tested, whether tests validate behaviour, whether the suite is reliable and maintainable, and whether test execution and coverage reporting are integrated into CI/CD.

Do not equate high code coverage with high test quality.

## Supported technology scope

Discover the actual stack before assessing. Potential technologies include:

- C#, .NET Framework, .NET Core and modern .NET
- ASP.NET Web API and MVC
- Entity Framework, EF Core and ADO.NET
- SQL Server and PostgreSQL
- NUnit, xUnit and MSTest
- Jenkins, SonarQube, Coverlet, OpenCover and Visual Studio Test Platform

Do not assume every application uses all these technologies.

## Assessment workflow

### 1. Repository discovery

Inspect the solution and project files, production projects, test projects, entry points, controllers, services, repositories, database components, dependency-injection registrations, test framework, test-run configuration, coverage configuration, Jenkins pipeline and SonarQube configuration.

Map production projects to their test projects. Do not modify application code during an assessment.

### 2. Test project quality

Evaluate test discovery and execution, framework configuration, dependencies, isolation, repeatability, readability, maintainability, naming and meaningful assertions.

Look for empty test projects, tests without meaningful assertions, duplicate or disabled tests, hardcoded environment dependencies, order-dependent tests and excessive setup complexity.

### 3. Application-layer coverage

First identify the real architecture and trace the actual call flow. Assess applicable responsibilities:

**Controller:** HTTP status codes, request validation, response contracts, exception handling, authorization where applicable, service invocation and boundary conditions.

**Service:** business rules, validations, conditional logic, calculations, dependency interactions, error handling, edge cases and exception propagation.

**Repository:** query behaviour, retrieval, persistence, filtering, sorting, null/empty results, transactions, database exceptions and mapping.

**Database access:** EF/EF Core and ADO.NET operations, stored procedures, SQL parameters, mapping, transactions, connection and command handling.

Do not assume all applications have these layers or that their call order is the same.

### 4. Test effectiveness

Review tests against production behaviour. Consider positive, negative, boundary, null, empty, invalid-input, exception, business-rule variation, database-failure and dependency-failure scenarios where applicable.

Identify code paths and business rules without adequate tests.

Potentially ineffective tests include tests with no meaningful assertions, tests that only assert no exception, tests that duplicate production logic, tests that only verify object construction, and tests that assert predetermined values without checking the component's responsibility.

Do not automatically classify all mocked tests as ineffective. Judge whether each test verifies the responsibility of the unit under test.

### 5. Database testing strategy

Classify tests clearly:

- **Isolated unit tests:** test a component without requiring a live database.
- **Database integration tests:** validate actual database interactions against a real or appropriately provisioned database.

Assess connectivity, schema availability, test-data setup and cleanup, transaction isolation, configuration, repeatability and environment dependencies.

Do not mandate database mocking. If tests require a real database, assess a dedicated test database or containerized database approach. If Jenkins cannot access the database, report this as an infrastructure/CI constraint separately from test quality. Do not mark a test invalid solely because Jenkins currently cannot connect.

### 6. Coverage assessment

Inspect available reports and SonarQube results. Assess line coverage, branch coverage when available, project/class/layer coverage, uncovered critical logic, exclusions, report paths and import configuration.

Coverage is an indicator, not proof of test effectiveness. Do not infer missing coverage values.

### 7. Jenkins and SonarQube

Inspect pipeline commands and configuration for build, test execution, test-result publishing, coverage generation, coverage publishing and SonarQube analysis.

Verify whether tests run, results are published, coverage reports are generated and imported, failures fail the pipeline appropriately, and exclusions are justified.

SonarQube analyzes imported test and coverage information; do not describe it as the test execution engine.

## Scoring

Use the scoring definitions and weighted model in `references/scoring-model.md`. Every score must have evidence. Mark unavailable evidence as **Not Assessed**, not as zero or an assumed score. Mark genuinely inapplicable dimensions N/A and recalculate using applicable weights.

## Findings

Every finding must include:

- Finding ID and category
- Severity and priority
- Affected project, class or component
- Evidence and observed condition
- Description and technical/business impact
- Recommended corrective action

Severity:
- **Critical:** major testing gaps affecting critical business functionality.
- **High:** important untested functionality or unreliable test execution.
- **Medium:** incomplete scenarios or maintainability concerns.
- **Low:** minor improvements or best-practice opportunities.

Distinguish confirmed findings from potential risks and assumptions.

## Recommendations

Make recommendations specific to the discovered architecture. Examples:

- Missing service business-rule tests → add focused service tests.
- Missing controller validation tests → add request/response scenarios.
- Untested SQL or ORM behaviour → add database integration tests.
- Missing branch scenarios → add tests for uncovered conditions.
- Jenkins cannot reach the database → provide a controlled test database environment.
- Missing coverage import → configure the coverage collector and SonarQube report path.
- Weak assertions → assert observable outcomes and relevant state.

Avoid recommending a full rewrite when targeted changes are sufficient.

## Required assessment output

1. **Executive summary:** application, stack, production/test project counts, test count if discoverable, score, classification, major findings and priorities.
2. **Architecture and test mapping:** layer, component, associated test project and assessment status.
3. **Coverage summary:** available line/branch/project/layer metrics and uncovered critical components.
4. **Findings:** ID, category, severity, description, evidence and recommendation.
5. **Improvement roadmap:** immediate, short-term and long-term actions.
6. **Scorecard:** dimension, score, weight, evidence and limitations.

Use actual repository information. Never invent components, test counts, results or coverage.

## Mandatory rules

1. Inspect source code and configuration before concluding.
2. Never equate coverage with test quality.
3. Do not recommend mocking every dependency by default.
4. Distinguish unit tests from integration tests.
5. Do not modify production code during assessment.
6. Do not invent test results, coverage or execution evidence.
7. Separate infrastructure constraints from code quality.
8. Respect existing architecture and test framework unless evidence supports change.
9. Make recommendations actionable and evidence-based.
10. Identify missing evidence and assessment limitations.

## Completion criteria

The assessment is complete when repository structure, architecture, test projects, layer mapping, available coverage, test effectiveness, database constraints and CI/CD integration have been assessed; findings are prioritized; and an evidence-based report is produced.

If a stage cannot be completed, state the limitation and its impact.
