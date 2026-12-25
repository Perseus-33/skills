# Systematic Debugging Examples and Reference Tables

Examples and checklists extracted from `SKILL.md`. See also [root-cause-tracing.md](../root-cause-tracing.md), [defense-in-depth.md](../defense-in-depth.md), and [condition-based-waiting.md](../condition-based-waiting.md).

## Multi-component diagnostic instrumentation example

When a failure crosses multiple layers (CI -> build -> signing, API -> service -> DB), log input, output, and environment propagation at every boundary before changing behavior:

```bash
# Layer 1: Workflow
echo "=== Secrets available in workflow: ==="
echo "IDENTITY: $([ -n "${IDENTITY:-}" ] && echo SET || echo UNSET)"

# Layer 2: Build script
echo "=== Env vars in build script: ==="
printenv IDENTITY >/dev/null 2>&1 && echo "IDENTITY in environment" || echo "IDENTITY not in environment"

# Layer 3: Signing script
echo "=== Keychain state: ==="
security list-keychains
security find-identity -v

# Layer 4: Actual signing
codesign --sign "$IDENTITY" --verbose=4 "$APP"
```

This isolates exactly which boundary drops or corrupts state (e.g., secrets -> workflow OK, workflow -> build broken).

## Common rationalizations

| Excuse | Reality |
| --- | --- |
| "Issue is simple, don't need process" | Simple issues have root causes too. Process is fast for simple bugs. |
| "Emergency, no time for process" | Systematic debugging is FASTER than guess-and-check thrashing. |
| "Just try this first, then investigate" | First fix sets the pattern. Do it right from the start. |
| "I'll write test after confirming fix works" | Untested fixes don't stick. Test first proves it. |
| "Multiple fixes at once saves time" | Can't isolate what worked. Causes new bugs. |
| "Reference too long, I'll adapt the pattern" | Partial understanding guarantees bugs. Read it completely. |
| "I see the problem, let me fix it" | Seeing symptoms != understanding root cause. |
| "One more fix attempt" (after 2+ failures) | 3+ failures = architectural problem. Question pattern, don't fix again. |

## Red flags checklist

Stop and return to Phase 1 if you catch yourself thinking:
- "Quick fix for now, investigate later"
- "Just try changing X and see if it works"
- "Add multiple changes, run tests"
- "Skip the test, I'll manually verify"
- "It's probably X, let me fix that"
- "I don't fully understand but this might work"
- "Pattern says X but I'll adapt it differently"
- "Here are the main problems: [lists fixes without investigation]"
- Proposing solutions before tracing data flow
- "One more fix attempt" when already tried 2+
- Each fix reveals a new problem in a different place

## Partner redirection signals

- "Is that not happening?" -- you assumed without verifying.
- "Will it show us...?" -- you should have added evidence gathering.
- "Stop guessing" -- you're proposing fixes without understanding.
- "Ultra-think this" -- question fundamentals, not just symptoms.
- "We're stuck?" -- your approach isn't working.
