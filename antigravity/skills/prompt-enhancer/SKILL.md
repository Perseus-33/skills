---
name: prompt-enhancer
description: >-
  Offers to upgrade and refine the user's prompt using Gemini Neon (High) before
  executing a task. Use whenever the user asks to enhance/improve a prompt, or
  when triggered by the global Neon Prompt Enhancer rule on a new non-trivial task.
---

# Neon Prompt Enhancer

Improves a raw user prompt into a sharp, detailed, unambiguous specification using
**Gemini Neon (High)** before starting work.

## When to Trigger

- **Automatic offer** (via global rule): On a new substantial request (feature,
  refactor, architecture, game/asset creation, debugging, or multi-step task).
- **Skip automatic offer** on trivial follow-ups (`yes`, `no`, `ok`, `update`,
  `push`, `commit`, quick factual questions, or when the user already gave a
  fully detailed spec).
- **Explicit request**: Always run immediately if the user says "enhance my
  prompt", "use prompt enhancer", or similar (no need to ask first).

## Workflow

1. **Ask the user first** (skip this step if the user explicitly requested enhancement):
   Call `ask_question` with a single question:
   - Question: `Want me to enhance this prompt with Gemini Neon before starting?`
   - Options:
     1. `(Recommended) Yes — enhance with Gemini Neon`
     2. `No — run as-is`

   If the user picks **No**, immediately execute their original prompt.

2. **Enhance the prompt with Gemini Neon (High)**:
   Call `invoke_subagent`:
   - `TypeName`: `research` (read-only; can inspect relevant workspace files so
     the enhanced prompt references real paths and conventions without making edits)
   - `Role`: `Neon Prompt Enhancer`
   - `Model`: `Gemini Neon (High)`
   - `Prompt`: Pass the user's raw prompt plus brief conversation/workspace context
     and instruct it to return a **single, ready-to-execute enhanced prompt** with:
     - **Clear Goal** (concise 1–2 sentence objective)
     - **Concrete Requirements & Scope** (specific behaviors, files/systems, edge cases)
     - **Constraints & Non-Goals** (what not to break or touch, honoring global user rules)
     - **Definition of Done / Verification** (exact checks or outputs to prove completion)
     - Keep it tight, direct, and actionable — no fluff or filler.

3. **Present & Confirm**:
   Show the enhanced prompt cleanly in a markdown block and call `ask_question`:
   - Question: `Use this Neon-enhanced prompt?`
   - Options:
     1. `(Recommended) Yes — execute enhanced prompt`
     2. `No — execute original prompt`

4. **Execute**:
   Run the chosen prompt immediately.
