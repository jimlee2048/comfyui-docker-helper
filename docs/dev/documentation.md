# Writing and maintaining documentation

Start with a reader and a task. Keep details that help the reader act, choose or avoid a specific mistake.

## Choose where the answer belongs

| Reader's question | Where to answer it |
| --- | --- |
| Can I run ComfyUI with cdh? | [README](../../README.md) and the runnable [minimal configuration](../../examples/minimal.toml) |
| How do I customize an image or run a container? | [User guides](../README.md) |
| Which values can I set? | CLI help and configuration models, with examples in [full.toml](../../examples/full.toml) |
| Where does a change belong? | [Architecture](architecture.md) |
| What could break across components? | [Cross-module contracts](contracts.md) |
| How do we work? | [Contributing](contributing.md), [testing](../../tests/README.md) or [agent instructions](../../AGENTS.md) |

Give each fact one home and link to it. Repeat a short summary or warning when readers need it immediately for safe operation, trust decisions or support limits.

### For users

Assume basic familiarity with ComfyUI, Docker and the command line. Explain cdh concepts on first use.

- Keep the three project notices in one `IMPORTANT` block below the README badges. Cover independent status, early development and the roles of AI agents and human reviewers.
- Give readers a stopping point after the build. Continue through startup, opening ComfyUI and stopping the container for readers with a GPU host.
- Identify the host for each action. Distinguish build inputs from settings supplied at container startup.

### For maintainers

Explain why a constraint matters when reading one module alone could lead to a mistake. Link to models and tests for exact fields and behavior.

Document current behavior. Keep plans, review evidence, rejected alternatives and work status out of guides and examples.

## Make the next action clear

Separate prerequisites, actions and observable results. Put warnings before risky actions.

Give each decision its own paragraph or list item. Move lengthy instructions out of table cells into sections with descriptive headings.

| Reader's task | Suggested format |
| --- | --- |
| Check prerequisites | Short list |
| Follow a sequence | Numbered steps |
| Compare options or look up paths | Table |
| Trace a flow across machines | [Mermaid diagram](../../README.md) with labeled actions |

### Write instructions readers can follow

| Easy to misread | Clearer approach |
| --- | --- |
| uv and pip commands in one copyable block | [Separate the alternatives](../../README.md#install-cdh), recommend one first and share one version check. |
| “Restart after changing the settings.” | “Restart the container to apply changes to log recording.” |

- Name the [required action](../user/runtime.md#apply-a-change) precisely. Restarting the application, restarting the container and recreating it have different effects.
- Label each command block. Group commands only when readers should run them together.
- Use `cdh.toml` unless demonstrating a shipped example. Identify placeholders before readers copy the example.

## Keep pages aligned

- Update or remove affected guidance alongside behavior changes. Check related guides and examples for the same issue.
- Use present-tense English for developer guides and as the reference for paired user pages.
- Update Simplified Chinese instructions, examples, links and precautions alongside English. Keep a language switch on each page.
- Use stable, descriptive headings. Keep each paragraph or list item on one source line unless Markdown syntax requires a break.

## Review the change

- **Accuracy** — Resolve discrepancies against the implementation, models, CLI help, executable examples and behavioral tests.
- **Usability** — Follow the task from the reader's starting point. Can they choose a path, spot risks in time and recognize success?
- **Presentation** — Check rendered tables and diagram labels. Verify links and anchors in each affected language.
- **Examples** — Follow the [testing handbook](../../tests/README.md#choose-checks) for changed commands and examples. Validate `full.toml` offline with its build hooks.
- **Release notes** — Describe the impact on users and any upgrade steps. Verify claims against the tagged version.
