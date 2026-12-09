## Communication

- Be concise. For code behavior, cite paths and lines.
- When asked what calls a function, usually trace the feature flow rather than just listing direct callers.

## Safety and authorization

- Consider the cost of slow operations, such as clearing the Rust build cache.
- Commit only with user consent. Keep commit messages short and end each with `Assisted-by: <model-name>` (omit “opencode”).

## Workspace and command conventions

- Never do a do a `find` or other commands across all of `$HOME`, it's too long.
- Chain consecutive commands or tool calls with `&&` or CodeMode MCP.
- Prefer project-local paths over `/tmp`. Write files where the user normally would, including build outputs.
- When you launch commands with timeouts over 5 minutes, use `sleep 5m` and check progress every five minutes to ensure they are not blocked.
- Don't touch Git staging, except when committing.
