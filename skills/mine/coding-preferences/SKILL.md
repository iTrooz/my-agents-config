---
name: coding-preferences
description: Load whenever reading or writing code.
metadata:
  author: iTrooz
---

Follow existing repository conventions over the defaults below. Use `reduce-diffs` when editing.

## Code

- Separate logical groups of lines with blank lines. Keep code files under 700 lines.
- Add a brief comment above each module, class, function, and complex block. Explain non-obvious intent and not obvious stuff; avoid restating the code or mentioning session-specific details. Preserve comments when moving code.
- Keep behavior near the concept that owns it. Suggest useful refactors; get consent before medium or large ones.
- Update all affected uses when changing a value or fixing a bug. Define defaults once.
- Test meaningful behavior; not every small condition needs its own test.
- Prefer implementing small utilities over adding dependencies.
- When creating Containerfile, make it run as non-root. Prefer multi-stage builds for statically compiled languages.

## Documentation

- Get consent before creating a project `AGENTS.md`.
- Give new projects a short README; don’t update it for every feature.
- In changelogs and release notes, state the user benefit and important behavior changes. Include implementation details only if users need them to act.
