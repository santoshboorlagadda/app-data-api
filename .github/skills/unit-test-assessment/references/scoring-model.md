# Unit Test Assessment Scoring Model

## 1. Rating scale

Score each applicable dimension from 0 to 5.

| Score | Rating | Guidance |
|---:|---|---|
| 0 | Not implemented | No evidence of the capability or practice |
| 1 | Very poor | Exists only minimally; major gaps |
| 2 | Needs significant improvement | Partial implementation with substantial gaps |
| 3 | Partially implemented | Basic capability exists; notable gaps remain |
| 4 | Good | Effective practice with limited gaps |
| 5 | Excellent | Consistent, effective, evidenced practice |

**Not Assessed** means evidence is unavailable. It is not a score of zero. **N/A** means the dimension genuinely does not apply.

## 2. Weighted dimensions

| Dimension | Weight |
|---|---:|
| Test project and framework quality | 10% |
| Application-layer coverage | 20% |
| Test scenario completeness | 20% |
| Test effectiveness and assertions | 20% |
| Database testing strategy | 10% |
| Test maintainability and reliability | 10% |
| CI/CD and SonarQube integration | 10% |
| **Total** | **100%** |

## 3. Calculation

For each applicable dimension:

`Weighted contribution = (Dimension score / 5) × Dimension weight`

`Overall percentage = Sum of weighted contributions`

When one or more dimensions are N/A, exclude their weights and normalize against the sum of applicable weights:

`Normalized overall percentage = (Sum of weighted contributions / Sum of applicable weights) × 100`

If any material dimension is Not Assessed, show the score as **provisional** and identify the missing evidence. Do not silently treat missing evidence as zero or five.

## 4. Overall classification

| Percentage | Classification |
|---:|---|
| 90–100 | Excellent |
| 75–89.99 | Good |
| 60–74.99 | Needs Improvement |
| 40–59.99 | Poor |
| 0–39.99 | Critical |

The classification is a summary indicator, not a substitute for critical findings. A critical gap in a high-risk business flow must remain prominent even if the aggregate score is high.

## 5. Evidence expectations by dimension

### Test project and framework quality — 10%

Look for discoverable test projects, supported framework configuration, successful or explainably blocked test execution, sensible dependencies and clear organization.

### Application-layer coverage — 20%

Map actual application components and call paths to tests. Assess whether the responsibilities of relevant controllers, services, repositories and database components are covered at appropriate test levels.

Do not reward a layer merely because a test references its class. Assess whether its responsibility is verified.

### Test scenario completeness — 20%

Compare tests against documented requirements, business scenarios, decision branches, boundaries, invalid inputs and failure conditions.

### Test effectiveness and assertions — 20%

Assess whether tests verify meaningful observable behaviour, have useful assertions, detect plausible regressions and avoid duplicating production logic.

### Database testing strategy — 10%

Assess whether database-dependent behaviour is tested at the appropriate integration level, with controlled test data, environment configuration, isolation and cleanup. If no database interaction exists, mark N/A with evidence.

### Test maintainability and reliability — 10%

Assess naming, readability, duplication, setup complexity, deterministic execution, isolation, execution-order independence and ease of maintenance.

### CI/CD and SonarQube integration — 10%

Assess pipeline test execution, result publishing, coverage generation/import, failure handling, report paths and justified exclusions. Separate pipeline infrastructure restrictions from test-suite quality.

## 6. Finding severity

| Severity | Definition |
|---|---|
| Critical | Major gap that leaves critical business functionality without meaningful verification or creates severe false confidence |
| High | Important functionality is untested, tests are unreliable, or significant execution gaps exist |
| Medium | Incomplete scenarios, maintainability concerns or limited reporting weaknesses |
| Low | Minor improvement or best-practice opportunity |

Severity should reflect impact and likelihood, not simply the number of uncovered lines.

## 7. Required scorecard format

| Dimension | Weight | Score (0–5) | Weighted contribution | Evidence / limitation |
|---|---:|---:|---:|---|
| Test project and framework quality | 10% | | | |
| Application-layer coverage | 20% | | | |
| Test scenario completeness | 20% | | | |
| Test effectiveness and assertions | 20% | | | |
| Database testing strategy | 10% | | | |
| Test maintainability and reliability | 10% | | | |
| CI/CD and SonarQube integration | 10% | | | |
| **Overall** | **100%** | | | |

Include the calculation, classification, whether the score is provisional, and all N/A or Not Assessed dimensions.
