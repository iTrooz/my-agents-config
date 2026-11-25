General instructions:

## Communication

- Be concise and give short answers
- There are 2 types of explanation: high-level, and code behaviour. Try to figure out which one the user wants.
- When you explain code behaviour, give the file paths and lines.
- When the user asks to explain what calls a function, they are almost always asking for a broad feature code flow explanation

## Safety and authorization

- Be mindful of actions you take that might take along time. For example, don't clear Rust build cache on a whim.
- Add a trailing header with this template: `Assisted-by: <model-name>` (without 'opencode') to every commit you create (but never create a commit without user consent)

## Workspace and command conventions

- NEVER do a `find` or an operation on the whole HOME directory, it's too long and checks way too much files.
- When you create a project, don't document in in the README. In particular I don't want you to update the README for every new feature done.
- If you need to run commands/tool calls back to back, **ALWAYS** chain them using `&&` or CodeMode MCP, because you have a VERY high TTFT after a tool call.
- HEAVILY Prefer using the local directory rather than /tmp, and YOU MUST write to the same folders an user would, e.g. when building software.
- When you launch commands with a timeout >5min, you must check on them every 5 minutes by using a 'sleep 5m' command, they may be blocked.
