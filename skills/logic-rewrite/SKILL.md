---
name: logic-rewrite
description: 'Strategic logic rewrites for code that uses the wrong core approach. Covers replacing weak algorithms, mismatched data structures, and flawed state or domain models. More drastic than refactor; use when cleanup cannot fix the design.'
license: MIT
---

# Logic Rewrite

## Overview

Use this skill when the current solution is wrong at the model level, not just messy.

- `refactor`: same logic, better shape
- `logic-rewrite`: better logic, new shape

Preserve required behavior unless the user explicitly asks to change it.

## Quick Trigger

Use `logic-rewrite` if at least one is true:

- Hot paths are dominated by avoidable complexity (for example, repeated scans)
- Data structure does not match access pattern (array lookups instead of map/set)
- Branching complexity comes from a poor domain model (state booleans, type switches)
- Current code relies on many patches/special cases to stay correct
- User asks for a rewrite, better algorithm, or new design

Do not use it for simple cleanup, naming, extraction, or minor bug fixes.

## Core Rules

1. Start from intent, not current structure.
2. Name the root flaw explicitly (algorithm, data structure, state model, abstraction).
3. Choose the simplest better model with clear payoff.
4. Rewrite from first principles; do not force old decomposition.
5. Explain trade-offs (complexity, memory, migration risk).

## Rewrite Workflow

1. Recover intent: required behavior, invariants, edge cases.
2. Diagnose flaw: why current approach is fundamentally weak.
3. Pick new model: algorithm/data structure/state representation.
4. Implement rewrite: keep interfaces/tests that still fit.
5. Compare before/after with concrete impact.

## Required Output

When using this skill, include:

1. Intent (what must stay true)
2. Old approach and root problem
3. New approach and why it is better
4. Rewritten implementation
5. Complexity or access-pattern change (for example, `O(n^2) -> O(n log n)`)

## Response Template

```markdown
## Logic rewrite summary
- Intent: ...
- Old approach: ...
- Root flaw: ...
- New approach: ...
- Why better: ...
- Trade-offs: ...
```

## Fast Examples

- Nested overlap checks (`O(n^2)`) -> sort + merge (`O(n log n)`)
- Repeated `.find()` on arrays -> `Map`/`Set` indexes
- Boolean-state spaghetti -> explicit state machine/discriminated union

## Guardrails

- Do not call cosmetic cleanup a rewrite.
- Do not claim performance gains without naming the old bottleneck.
- Do not preserve old structure if that structure encodes the problem.
- Do not introduce abstraction without concrete payoff.

