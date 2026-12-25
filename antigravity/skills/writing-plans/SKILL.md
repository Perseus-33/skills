---
name: writing-plans
description: Use when you have a spec or requirements for a multi-step task, before touching code
---

# Writing Plans

Write implementation plans for an engineer who has not seen this codebase or spec. Lock down what they cannot deduce alone: exact file paths, names and signatures, spec values, and tests proving each task. Bite-sized tasks. DRY. YAGNI. TDD. Frequent commits.

**Announce at start:** "I'm using the writing-plans skill to create the implementation plan."

**Save plans to:** `docs/plans/YYYY-MM-DD-<feature-name>.md` (user preferences override this default).

## Scope Check

If a spec spans multiple independent subsystems, split it into separate plans -- one per subsystem -- each delivering working, testable software on its own.

## File Structure

Map every file to create or modify and its single clear responsibility before defining tasks:
- Clear boundaries, well-defined interfaces, focused files that fit in context.
- Co-locate files that change together (split by responsibility, not technical layer).
- Respect existing repo conventions; only propose restructuring files that have grown unwieldy.

## Task Right-Sizing & Step Granularity

A task is the smallest unit that carries its own test cycle and merits an independent review gate. Fold setup/config/docs into the task that needs them; split only where one task could be rejected while its neighbor is approved.

Each step is one checkable action:
- Write the failing test
- Run it to verify failure
- Implement minimal code to pass
- Run tests to verify pass
- Commit

## Plan Template

Use the full header (`Goal`, `Architecture`, `Tech Stack`, `Spec`, `Global Constraints`, `Review Focus`) and task structure (`Files`, `Interfaces` with `Consumes`/`Produces`, checkbox steps): [references/plan-template.md](references/plan-template.md).

## What a Step Must Contain

Unambiguous, not complete:
- **Test step:** name and assertions with exact spec values.
- **Code step:** exact signature, file path, and spec-pinned values (body only for algorithms not determined by signature/tests or exact required copy).
- **Verification step:** exact command and expected pass output.
- **Cross-task reference:** cite the owning task's `Interfaces` block; do not duplicate its code.

Avoid vague placeholders ("TBD", "handle edge cases", "add appropriate validation") and avoid transcribing full implementations longer than the plan should be.

## Self-Review

Check your own plan before presenting it:
1. **Spec coverage:** every requirement maps to a task.
2. **Step scan:** every step is unambiguous without transcribing unnecessary bodies.
3. **Type consistency:** signatures, names, and properties match across tasks.
4. **Review Focus:** five uncovered input classes/failure modes listed, each with a test added to its owning task.
5. **Proportion:** plan stays concise relative to the spec.

Fix issues inline before handoff.

## Execution Handoff

Link the saved plan for the user to review. If an execution method was already specified, confirm the plan captures what they want and proceed. Otherwise offer:
- **Subagent-driven** -- a fresh subagent implements each task with independent review after each, then a whole-branch review (`requesting-code-review`).
- **Native** -- implement all tasks in this session, then one whole-branch review at the end.

Recommend one based on task coupling, count, and mistake cost, then ask the user to confirm before implementing.
