# Global User Rules

## Google Colab GPU Policy
- Whenever running tasks on Google Colab, **always use A100 GPU units** (the strongest available Colab tier).
- Never select or fall back to T4 or weaker GPU tiers without explicit user approval.

## Built-In Neon Prompt Enhancer
- On any new substantial task (building features, refactoring, designing systems, creating assets/VFX/animations, or multi-step work), **first ask the user** via `ask_question` if they want their prompt enhanced with **Gemini Neon** using the `prompt-enhancer` skill (`~/.gemini/config/skills/prompt-enhancer/SKILL.md`).
- Skip asking on short follow-ups or confirmations (`yes`, `no`, `update`, `push to github`, simple factual questions) or when the user says `skip enhance`.
- If the user says yes (or explicitly asks to enhance a prompt), follow the `prompt-enhancer` skill to rewrite and define the prompt with `Gemini Neon (High)` before executing.

