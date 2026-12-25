---
name: systematic-debugging
description: Use when encountering any bug, test failure, or unexpected behavior, before proposing fixes
---

# Systematic Debugging

**Core principle:** ALWAYS find root cause before attempting fixes. Symptom fixes are failure.

## The Iron Law

```text
NO FIXES WITHOUT ROOT CAUSE INVESTIGATION FIRST
```

Do not propose fixes until Phase 1 is complete.

## When to Use

Apply to ANY technical issue (test failures, production bugs, unexpected behavior, perf issues, build/integration failures), especially when under time pressure, after previous fixes failed, or when "just one quick fix" feels obvious.

## The Four Phases

Complete each phase before advancing.

### Phase 1: Root Cause Investigation

1. **Read error messages completely** -- stack traces, line numbers, file paths, error codes.
2. **Reproduce consistently** -- identify exact steps; if non-reproducible, gather more data rather than guessing.
3. **Check recent changes** -- `git diff`, recent commits, dependency/config/environment changes.
4. **Instrument multi-component boundaries** -- log data entering/exiting, config, and env propagation at each layer, run once, and locate the failing component. (Example: [references/debugging-examples.md](references/debugging-examples.md).)
5. **Trace data flow backward** -- find where the bad value originates and fix at the source, not the symptom. See [root-cause-tracing.md](root-cause-tracing.md).

### Phase 2: Pattern Analysis

1. **Find working examples** of similar code in the same codebase.
2. **Compare against references** completely -- read every line, do not skim.
3. **List every difference** between working and broken (do not assume "that can't matter").
4. **Understand dependencies** -- required config, environment, and assumptions.

### Phase 3: Hypothesis and Testing

1. **Form a single hypothesis**: "I think X is the root cause because Y."
2. **Test minimally**: smallest possible change, one variable at a time.
3. **Verify before continuing**: confirmed -> Phase 4; rejected -> form a new hypothesis (do not stack fixes).
4. **When you don't know**: say so, research more, or ask.

### Phase 4: Implementation

1. **Create a failing test case** (automated if possible, minimal repro script otherwise) before fixing.
2. **Implement a single fix** targeting the root cause -- no bundled refactors or "while I'm here" edits.
3. **Verify the fix** -- run the failing test and surrounding checks; use `verification-before-completion` before claiming success.
4. **If < 3 fixes failed**: return to Phase 1 with the new evidence.
5. **If >= 3 fixes failed: STOP and question the architecture.** Each fix spawning new problems or coupling signals a flawed design, not a missed tweak. Discuss fundamentals with the user before trying Fix #4.

## Quick Reference

| Phase | Key Activities | Success Criteria |
| --- | --- | --- |
| **1. Root Cause** | Read errors, reproduce, check changes, gather evidence | Understand WHAT and WHY |
| **2. Pattern** | Find working examples, compare | Identify differences |
| **3. Hypothesis** | Form theory, test minimally | Confirmed or new hypothesis |
| **4. Implementation** | Create test, fix, verify | Bug resolved, tests pass |

## When Process Reveals "No Root Cause"

If investigation proves the issue is genuinely environmental, timing-dependent, or external: document findings, add appropriate handling (retry, timeout, clear error), and add monitoring/logging. (95% of "no root cause" cases are actually incomplete investigation.)

## Red Flags & Rationalizations

Stop and return to Phase 1 whenever you reach for "quick fix", "multiple changes at once", "skip the test", "one more fix attempt", or assume without verifying. Full checklist, rationalizations table, and partner redirection signals: [references/debugging-examples.md](references/debugging-examples.md).

## Supporting Techniques

- [root-cause-tracing.md](root-cause-tracing.md) -- trace bugs backward through call stacks
- [defense-in-depth.md](defense-in-depth.md) -- validate at multiple layers after finding root cause
- [condition-based-waiting.md](condition-based-waiting.md) -- replace arbitrary timeouts with condition polling
