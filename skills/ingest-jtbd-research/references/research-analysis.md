# Reading research through the JTBD lens

Analyze one source at a time and return proposals. Nothing here writes to the base.

## Inputs

The source file, the project, the performer when known, and a snapshot of existing entries (ID, type, statement, parent).

## Method

1. Read the whole source. Note each moment where the participant says what they are trying to achieve, how they do it, what goes wrong, how they judge success, what they use instead, how they feel and how they want to be seen. Note the forces around each alternative: what pushed them to look elsewhere (Push), what attracted them (Pull), what worried them (Anxiety) and what kept them where they were (Habit).
2. Group the notes by topic, and find for each group the statement that best expresses the participant's main job.
3. Order the remaining notes in each group as job steps, and attach each success criterion as an outcome to its step.
4. Order the groups relative to each other.
5. Rewrite every statement in the base's grammar.
6. Match each proposal to the snapshot by meaning: MATCH with the existing ID, or NEW.
7. Take 1 to 3 short verbatims per proposal. Replace names with a participant code (P01 when none is given) and remove emails, companies and identifying details.

## Rules

Propose only what the source supports. A job or force needs a quote; hunches go under open questions. Forces describe the participant's situation, never a product feature. Ask "why" to move up to a main job and "how" to move down to steps. Keep quotes short and verbatim after anonymizing.

## Output

```
# Source: <file> · Participant: <code> · Performer: <name or proposal>

## Matches
| Existing ID | Statement | Quotes |

## New proposals
| Kind | Proposed statement | Parent | Step | Quotes |

## Forces
| Alternative | Force | Statement | Quotes |

## Open questions
- ...

## Summary
Up to 3 lines: what this participant is mainly trying to get done, the biggest struggle and the current alternative.
```
