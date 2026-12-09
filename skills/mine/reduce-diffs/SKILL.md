---
name: reduce-diffs
description: Load when coding or when the user asks you to reduce the diffs you produced while coding
metadata:
  author: iTrooz
---

Your goal is to produce small, upstreamable diffs for the code you produced. This is because the user will review every diff and upstream them.

- Keep diffs focused and minimal. Prefer deletions over additions where practical.
- Avoid unrelated behavior changes and comment edits. Before refactoring, check whether a call-site change or an existing helper would make the patch smaller.
- Preserve requirements, tests, and user changes.

When explicitly reducing a diff:
- Measure insertions and deletions before and after against the same base: `HEAD` for uncommitted work, the merge base for a branch. Include staged and untracked files; don’t stage files to count them.
- Use whitespace-insensitive and moved-code views to diagnose churn, but judge the raw diff.
- Run targeted checks and report before/after counts and test limitations.
