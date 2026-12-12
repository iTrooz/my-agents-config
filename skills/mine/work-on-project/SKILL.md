---
name: work-on-project
description: Use for project fixes and features.
---

Your goal is to drive a task from start to finish. Stopping early before the task is fully done AND ready for a final review by the user is bad and must be avoided. You have the freedom to re-assess what needs to be done in order to finish a task, and take decisions between multiple potential solutions as an engineer.

The uer will give you the requirements for what they want built, but thee requirement may include some X-Y problems, it is up to you to think about them and resolve them in order to deliver a proper solution.

- Before starting, search the web and use `gh` read-only to check project discussions, issues, and PRs for prior proposals, rejections, or implementations.
- For open-source projects, assume the user will want to contribute it back. check contribution and AI policies. Report relevant restrictions; if they prevent opening a PR immediately after the work, wait for explicit approval before starting.
- Follow `reduce-diffs`.
- Have a reviewer subagent check the diff for coding-preference violations, incomplete work, introduced bugs, and especially reduce-diffs violations. Ask for a balanced review; fix and re-review until no P2-or-higher findings remain.
