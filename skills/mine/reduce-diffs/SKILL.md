---
name: reduce-diffs
description: Load when coding or when the user asks you to reduce the diffs you produced while coding
metadata:
  author: iTrooz
---

Your goal is to produce small, upstreamable diffs for the code you produced. This is because the user will review every diff and upstream them.

Some NON-EXHAUSTIVE rules:
- Go out of your way to make sure the diffs are focused and minimal.
- The user doesn't like additions in diffs, but deletions are okay, especially when removing the old implementation of a feature you're overhauling.
- Don't edit existing comments for no reason
- Don't refactor without a good reason
- DO NOT introduce new behaviour or produce unecessary diffs for the thing you are working on.

What another agent said:
- Measure before editing. Identify the intended base (HEAD for uncommitted work, the merge base for a branch review). Record insertions and deletions, and account for staged and untracked files. Don’t stage files just to count them.
- Diagnose churn before refactoring. Compare the raw diff with git diff -w, and use --color-moved to spot relocated code. Use those views to locate noise, but measure success against the raw diff. Look first for a way to change the adapter or call site while leaving the existing implementation in place.
- Deduplicate the new code first. Look for existing helpers, settings, and tests. Reuse them only if they preserve the intended behavior and make the whole patch smaller. Don’t build a shared abstraction just because two implementations look similar.
- Preserve behavior, coverage, and user work. Don’t remove requirements, weaken assertions, touch unrelated code, or undo user changes to improve the count. If a meaningful reduction requires a tradeoff, present it separately.
- Verify the result. Rerun targeted tests and diff checks. Report before/after insertions and deletions against the same base, including new files. Distinguish reduced review noise from actual code removed, and state what wasn’t tested.
