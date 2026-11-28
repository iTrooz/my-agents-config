---
name: coding-preferences
description: Apply the user's general coding and repository preferences whenever doing software development work, including editing, reviewing, testing, refactoring, or code-related things. Load this skill for all coding tasks, even when the user does not explicitly mention preferences.
metadata:
  author: iTrooz
---

# Medium priority

## General

- Create code blocks by adding empty lines where necessary for readability / be able to reason about blocks of the code. Code blocks are always more than 1 line.
- Code files should never be 700+ lines long.
- Do not create AGENTS.md in projects without user consent
- When you create a project, add a README with very light content. In particular I don't want you to update the README for every new feature done.
- When you make a commit, don't include a large description
- Be skeptical of adding new dependencies, prefer reimplementing small utilities yourself instead.
- For changelogs and release notes, summarize outcomes for users, not the implementation. State the main benefit and any important behavior change; omit secondary improvements and technical details unless users need them to act. Completeness is not the goal.
- When creating a Containerfile, always make it run as non-root, and try to use multi-stage builds for languages that can be compiled statically.
- Be skeptical of adding new dependencies, prefer reimplementing small utilities yourself instead.

## Comments

- Add a small comment above every module/class/function/etc.., and complicated code blocks
- Keep comments minimal. Explain why only when it isn't obvious from the code; don't describe implementation details or restate what the code does.
- Comments should not leak details specific to a debugging session, e.g. if you create a helper to fix a bug with file selection, do not put "fixes the bug I found with a **.md** file", the "md" is too specific and confusing for people later. Another example: don't use paths like /tmp/opencode in projects, because it is opencode specific stuff.

## Architecture and scope

- Following good architecture modularity practices: Keep behavior near the concept that owns it; avoid putting unrelated logic in central data structures.
- Suggest the user refactors that might be good, but don't do medium to large refactors without user consent

## Editing the codebase

- When applying a fix/correction, or modifying a magic value variable, modify/delete corresponding elements it in all related places.
- Do not duplicate, e.g. do not put an env var default value in multiple places
- Tests must be meaningful, not every condition/small feature needs a unit test.

# High-priority

- YOU KEEP SKIPPING THIS ONE, DON'T: you MUST do the smallest changes that satisfies the user request (you MUST minimize diffs), and you MUST preserve existing unrelated behavior.
- In existing codebases, while acting on the user's request, you must REUSE EXISTING CONVENTIONS. If repository has an established convention of doing X, do X, disregard the coding rules if necessary.
