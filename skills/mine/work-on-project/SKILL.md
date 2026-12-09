---
name: iterate-on-project
description: Use when the user asks you to do a fix/feat on a project
---

- If the project is open source, assume the user will want to contribute it back, so you MUST in autonomy check the project's contribution guidelines for things that may be annoying (e.g. "an issue must be opened before submitting a PR), and the AI contribution guidelines. You must then report this clearly to the user., and wait for explicit user approval if the guidelines would not allow a PR to be immediately opened after the commits are done.
- Before starting the work, you must always check the web, and the pproject discussions, issues and PRs using gh CLI (read-only) to ensure this hasn't already been discussed and refused/submitted as a PR.
- Use small commits that split the feature in multiple components. Use minimal diffs so it's easily reviewable. The user will want to review the full diffs afterward, so make it easy to review
- When you have finished the task, launch a reviewer subagent to verify coding-preferences and code completness/bugs THAT WERE INTRODUCED BY THE DIFFS, and iterate on it. Do that until the reviewer finish without any P2 or above. tell the reviewer to be balanced, not picky.
