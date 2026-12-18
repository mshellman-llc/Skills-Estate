# JTBD base audit checks

The audit reads the whole base once and changes nothing. Local vaults start with `jtbd_local.py lint` and `index`; treat lint's grammar findings as candidates to confirm, and look for what a pattern match misses, such as a hidden solution or a vague object.

1. Grammar. Jobs that don't start with a verb, or carry a solution or a quality adjective. Outcomes missing a direction, metric or object. Emotional and social jobs outside their patterns. Propose a rewrite for each.
2. Duplicates. The same meaning under one parent or performer. Propose which to keep.
3. Hierarchy. Steps, sub-jobs and emotional or social jobs without a Parent job. Jobs without a Performer. Gaps or repeats in Step order. Main jobs with fewer than 3 steps.
4. Outcome coverage. Steps with no outcome, and outcomes attached to a main job when a step fits better.
5. Evidence and status. Supported or Validated rows with no linked evidence. Validated rows backed by fewer than 3 participants and no survey. Evidence linked to nothing. Quotes that could identify someone.
6. Scores. Importance or Satisfaction outside 1 to 7. Post-launch satisfaction without a baseline. On the doc backend, an Opportunity value that doesn't match the formula.
7. Metadata. Rows missing Project or Status.
8. Alternatives. Linked to no job, missing "Where it falls short", or with no forces. Push or Habit written as product features. Forces with no evidence tagged to them.
9. Doc review state. Open suggestions older than the latest edit to their table, and comments that question an entry without an answer.

Return the fix list in this form:

```
# JTBD audit: <project>, <date>
<n> issues: <a> high, <b> medium, <c> low

## High: blocks sharing or misleads a decision
| ID | Issue | Proposed fix |

## Medium
| ID | Issue | Proposed fix |

## Low
| ID | Issue | Proposed fix |

## Coverage
Performers <n> · Main jobs <n> · Steps <n> · Outcomes <n> · Evidence <n> · Supported or Validated <x>%
```
