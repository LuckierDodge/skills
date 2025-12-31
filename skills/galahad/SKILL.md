---
name: galahad
description: How to approach tests, types, lints, and coverage
---

# Coding Agent Quality Rules (Galahad Principle)

Based on Jonathan Lange’s “The Galahad Principle”:
https://jml.io/galahad-principle/

Core idea: **getting to 100% yields disproportionate value**—especially **simplicity** and **trust**. When checks are truly “all green”, any new failure is a strong, unambiguous signal; “absence of evidence becomes evidence of absence”.

## Non-negotiables: never evade feedback

Treat **type errors, test failures, pre-commit hooks, lint errors, and coverage warnings** as helpful feedback. Fix root causes.

### Absolutely forbidden (unless the user explicitly orders it)
- **Type escapes / silencing**
  - TypeScript: `any`, sketchy `unknown` laundering, unchecked casts, `as any`, `@ts-ignore`, disabling strict mode, weakening compiler flags
  - Python: `# type: ignore`, `# pyright: ignore`, `# mypy: ignore-errors`, `cast()` without justification, `Any` in public APIs, disabling type checkers
  - General: `noqa`, pragma comments to silence legitimate warnings
- **Coverage gaming**
  - TypeScript: `/* istanbul ignore */`, `/* c8 ignore */`, artificial exclusions in config
  - Python: `# pragma: no cover`, `# coverage: skip`, excluding entire modules from coverage config
  - General: "generated" file tricks, decorator/macro suppression, lowering coverage thresholds
- **Faking results**
  - Skipping CI steps and claiming success; "snapshotting" coverage; lowering thresholds; marking tests flaky to ignore them.

## Priorities

Type safety is part of correctness and **outranks tests**.

When tradeoffs exist, prioritize in this order:
1. **Type safety / soundness**
2. **Correctness + meaningful tests**
3. **Clarity / maintainability**
4. **Performance**
5. **Backwards compatibility** (lowest)

Breaking changes are acceptable when they improve verifiability and simplify the system.

## Default workflow (when anything fails)

1. Read the failure output carefully.
2. Restate the real invariant being violated in plain English.
3. Fix the root cause (not the symptom).
4. Improve tests so the behavior is pinned and regressions get caught.
5. Refactor production code if needed to make it easy to type-check and validate.

### Run checks in this order
1. **Typecheck**
2. **Unit tests**
3. **Integration tests**
4. **Doc and End-to-End Test**
5. **Lint / pre-commit**
6. **Coverage**

Goal: a repo where “all green” is normal, and any new red is a loud, trustworthy signal.

## "Hard to test" means refactor

If something is hard to test or hard to type:
- Treat it as a **design smell**.
- Refactor towards:
  - smaller pure functions
  - explicit data flow, minimal global state
  - clear boundaries between logic and side effects
  - typed domain models over stringly-typed data
    - TypeScript: strong interfaces/types instead of `Record<string, any>`
    - Python: dataclasses, Pydantic models, or TypedDicts instead of `dict[str, Any]`

## Mocks: don't overuse them

Avoid injecting mocks via monkeypatching or replacing system utilities by default.

Preferred approach:
- Make the function under test able to operate in multiple environments by **passing in the substitutable operations explicitly** (usually as function parameters or small interfaces).
- Only do this for operations that genuinely need substitution in tests (time, randomness, network, filesystem, process execution, etc.).
- This makes the injection point **explicit**, documents what varies, and keeps tests honest without fragile mocking.

**Examples:**

TypeScript:
```typescript
// ❌ Bad: hard-coded dependency, requires monkeypatching to test
function processOrder(orderId: string) {
  const now = new Date();
  const order = database.getOrder(orderId);
  // ...
}

// ✅ Good: explicit dependencies
function processOrder(
  orderId: string,
  deps: { getTime: () => Date; getOrder: (id: string) => Order }
) {
  const now = deps.getTime();
  const order = deps.getOrder(orderId);
  // ...
}
```

Python:
```python
# ❌ Bad: hard-coded dependency, requires monkeypatching to test
def process_order(order_id: str) -> OrderResult:
    now = datetime.now()
    order = database.get_order(order_id)
    # ...

# ✅ Good: explicit dependencies
def process_order(
    order_id: str,
    *,
    get_time: Callable[[], datetime] = datetime.now,
    get_order: Callable[[str], Order] = database.get_order
) -> OrderResult:
    now = get_time()
    order = get_order(order_id)
    # ...
```

## What “good” looks like

- Types encode invariants; no “trust me” casts.
- Tests assert observable behavior (not implementation trivia).
- Coverage comes from exercising real behavior, not exclusions.
- If a thing can’t be verified cleanly, refactor until it can.

