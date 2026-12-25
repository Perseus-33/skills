# Implementation Plan Template

Copy this header and task structure when creating a plan under `docs/plans/YYYY-MM-DD-<feature-name>.md`.

## Plan Document Header

```markdown
# [Feature Name] Implementation Plan

> **For agentic workers:** Execute this plan task-by-task using checkbox (`- [ ]`) syntax for tracking.

**Goal:** [One sentence describing what this builds]

**Architecture:** [2-3 sentences about approach]

**Tech Stack:** [Key technologies/libraries]

**Spec:** [path to the spec/design doc this plan implements -- executors read both]

## Global Constraints

[Project-wide requirements: version floors, dependency limits, naming/copy rules, platform requirements -- one line each, exact values copied verbatim from the spec.]

## Review Focus

[The five input classes or failure modes the spec implies but no task's tests exercise that are most likely to bite users -- one line each, naming input/condition and expected behavior. Add a test pinning each line to the task that owns the code.]

---
```

## Task Structure

````markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file.py`
- Modify: `exact/path/to/existing.py`
- Test: `tests/exact/path/to/test.py`

**Interfaces:**
- Consumes: [what this task uses from earlier tasks -- exact signatures]
- Produces: [what later tasks rely on -- exact function names, parameter and return types]

- [ ] **Step 1: Write the failing test**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/path/test.py::test_name -v`
Expected: FAIL with "function not defined"

- [ ] **Step 3: Implement `function(input: InputType) -> ResultType` in `exact/path/to/file.py`**

One line on approach when signature and test leave a choice; include a code block only for an algorithm they do not determine.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/path/test.py::test_name -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "add specific feature"
```
````
