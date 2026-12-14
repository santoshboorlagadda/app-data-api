# Market Data API — Test Scenario Template

Use this template to document business-requirement-driven test scenarios before or alongside implementation. Remove sections that are not relevant; do not fill unknown values with guesses.

## 1. Scenario metadata

| Field | Value |
|---|---|
| Scenario ID | MD-UT-001 |
| Title | |
| Status | Proposed / Implemented / Executed / Blocked |
| Priority | Critical / High / Medium / Low |
| Test level | Unit / Database integration / API integration / Gateway integration |
| Requirement source | Wiki reference file, heading, page URL or ID |
| Related business rule | |
| Related Kong configuration | |
| Related workflow | |

## 2. Requirement and implementation traceability

| Item | Details |
|---|---|
| Business requirement | |
| Expected behaviour | |
| Production project | |
| Target class | |
| Target method | |
| Relevant dependency/dependencies | |
| Relevant branch or condition | |
| Existing test file/method, if any | |

## 3. Test case

**Test name:** `MethodName_StateUnderTest_ExpectedBehaviour`

**Preconditions:**

- 

**Input / test data:**

| Input field | Value | Notes |
|---|---|---|
| | | |

**Steps:**

1. Arrange:
2. Act:
3. Assert:

**Expected result:**

- Return value / response:
- State change / persistence:
- Exception or error details:
- Relevant dependency interaction:

## 4. Scenario variations

| Variation ID | Condition | Expected outcome | Covered by test? |
|---|---|---|---|
| MD-UT-001-A | Happy path | | Yes / No |
| MD-UT-001-B | Invalid input | | Yes / No |
| MD-UT-001-C | Boundary condition | | Yes / No |
| MD-UT-001-D | Missing/null/empty data | | Yes / No |
| MD-UT-001-E | Dependency or database failure | | Yes / No / N/A |

Add or remove variations according to the actual requirement. Do not assume every variation applies.

## 5. Test implementation details

| Field | Value |
|---|---|
| Test project | |
| Test file | |
| Test method(s) | |
| Framework | NUnit / xUnit / MSTest |
| Test data source/builder | |
| Test doubles used and why | |
| Real infrastructure required | |
| Cleanup strategy | |

## 6. Execution evidence

| Field | Value |
|---|---|
| Execution command | |
| Environment | |
| Execution date | |
| Result | Not run / Passed / Failed / Blocked |
| Failure details | |
| Coverage report reference | |

Do not mark a scenario Passed unless it was executed successfully.

## 7. Gaps, assumptions and review

**Documentation gaps or conflicts:**

- 

**Implementation questions:**

- 

**Assumptions requiring confirmation:**

- 

**Reviewer notes:**

- 

## 8. Completion checklist

- [ ] Requirement source identified.
- [ ] Expected behaviour is documented.
- [ ] Target implementation path is verified.
- [ ] Correct test level selected.
- [ ] Positive and applicable negative/boundary cases considered.
- [ ] Assertions validate observable behaviour.
- [ ] Test follows repository conventions.
- [ ] Test execution status is evidenced.
- [ ] Remaining gaps and assumptions are recorded.
