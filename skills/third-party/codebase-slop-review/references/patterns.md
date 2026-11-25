# Pattern checklist

Use these as hypotheses, not automatic violations. For each candidate, establish a cost, inspect its context, and consider the justification column. These patterns occur in both human-written and generated code.

| Pattern | Evidence to investigate | Possible justification / false positive |
| --- | --- | --- |
| Speculative generality | Unused configuration, generic frameworks for one concrete case, extension hooks without consumers or a documented need | Public SDK compatibility, documented upcoming requirement, intentionally stable plugin contracts |
| Abstraction inflation / middle men | Pass-through service/repository/factory layers that add navigation and obscure ownership without enforcing a useful contract | Boundary isolation, framework requirements, independent lifecycle or policy |
| Excessive defensive code | Revalidating already-established internal invariants at every layer; impossible branches; fallback values masking programmer errors | Untrusted input, persisted older data, cross-process boundaries, unreliable external APIs |
| Error laundering | Broad catches returning empty collections or success; retries with no error classification, bound, or cancellation; discarded causes | Explicit best-effort behavior with observability and bounded failure semantics |
| False completeness | TODO-backed success paths, ignored arguments, fake implementations wired into production, advertised features disconnected from behavior | Explicit prototypes, test doubles, clearly unsupported optional behavior |
| Cargo-cult complexity | Caches, queues, locks, event buses, state machines, or concurrency added without a demonstrated problem, introducing invalidation or ordering risk | Measured constraints, real asynchronous lifecycle, required coordination |
| Duplicated knowledge | Divergent defaults, parsers, validation rules, copied business logic, repeated type dispatch that must change together | Independent domain meanings, simple duplication cheaper than coupling |
| Inconsistent local inventions | Several competing wrappers, naming models, error conventions, or state representations for the same concept | Deliberate subsystem boundaries or an explicit incremental migration |
| Type theater | Unchecked casts, `any` escape hatches, non-null assertions, branded types bypassed at creation, types that misrepresent runtime values | Narrow validated interop boundary; prove the invariant before flagging |
| Boolean/configuration soup | Flags enabling contradictory states, options never used, many knobs without coherent use cases | Genuine public compatibility or independent user-facing settings |
| Indirection hiding coupling | Message chains, feature envy, globals, hidden I/O, action-at-a-distance state mutation, data clumps copied across unrelated owners | Framework idioms, immutable data pipelines, useful local grouping |
| Misplaced responsibility | God modules, divergent change, shotgun surgery, one feature's policy scattered across unrelated components | Cohesive orchestration, intentionally thin adapters, generated wiring |
| Shallow tests / test theater | Only asserting mocks were called, tautological assertions, snapshots masking semantics, happy paths with no meaningful output checks | A mock-call assertion is meaningful when the interaction itself is the contract |
| Implementation-coupled tests | Tests mirror private control flow, heavily mock the subject, break on harmless refactoring while missing observable failures | Protocol tests for a real boundary; narrow unavoidable framework seams |
| Decorative documentation | Comments narrating obvious operations, verbose boilerplate drowning intent, stale claims, examples that cannot match the API | Public API docs, legal notices, explanation of non-obvious constraints |
| Dependency inflation | A dependency or homegrown subsystem used for trivial work despite an existing local/platform capability | Edge-case correctness, established ecosystem integration, audited specialized behavior |
| Lifecycle negligence | Repeated subscriptions, abandoned timers, missing cleanup, stale async results, swallowed cancellation | Process-scoped ownership, framework-managed cleanup; trace actual lifetime |
| Premature optimization | Memoization, caching, batching, or custom algorithms without demonstrated need and with concrete extra correctness risk | Measured hot path or documented resource/latency constraints |

## Classical smell baseline

Retain the upstream skill's useful questions without turning them into refactoring mandates:

- **Mysterious names:** can callers understand the operation or value without reading its implementation?
- **Feature envy:** does behavior belong nearer the data or policy it repeatedly reaches into?
- **Data clumps / primitive obsession:** do repeated values conceal a real invariant that one small domain type would enforce?
- **Repeated switches:** is duplicated dispatch knowledge already causing inconsistent behavior?
- **Message chains / middle men:** does indirection expose internals or merely relay calls without a useful boundary?
- **Refused bequest:** does inheritance require implementers to reject most of the promised contract?
- **Shotgun surgery / divergent change:** are change boundaries misaligned with responsibility boundaries?

Prefer the simplest correction that fits the repository. Do not mechanically replace switches with polymorphism, duplicate lines with a shared framework, or primitives with classes. Those prescriptions can create the very over-engineering being reviewed.

## Calibrated examples

**Report:** An internal parser validates an enum, but three downstream functions each re-parse it and silently substitute different defaults. Trace the producer and consumers; show how an invalid assumption becomes inconsistent behavior. Recommend one owned validation boundary and an explicit internal invariant.

**Do not report:** An HTTP handler validates external input even though TypeScript annotates it. Static types do not establish runtime trust.

**Report:** A factory/registry/strategy chain has one private implementation, no external registration, and forces edits in six places for every new option. Cite the consumers and change surface; propose direct dispatch rather than a new framework.

**Do not report:** A public plugin registry has only one bundled plugin. External consumers and a documented extension contract can justify the abstraction.

**Report:** A failure-path test passes because it asserts that a mock was called, while the production catch returns success after a failed write. Cite the test and the real failure path; recommend an observable failure assertion.

**Do not report:** A test verifies an outgoing webhook call because emitting that exact request is the observable contract.
