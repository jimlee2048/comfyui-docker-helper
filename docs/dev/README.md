# Developer guides

| I need to… | Guide |
| --- | --- |
| Set up the repository or prepare a pull request | [Contributing](contributing.md) |
| Locate the code for a change | [Architecture](architecture.md) |
| Check a decision that affects several components | [Cross-module contracts](contracts.md) |
| Select tests or plan a live run | [Testing](../../tests/README.md) |
| Publish a package or recover a failed release | [Releasing](releasing.md) |

For installation and operation, use the [user guides](../README.md).

## Maintain documentation

Write for one reader with one purpose. Update or remove affected guidance in the same change as the behavior.

| Reader's question | Where the answer belongs |
| --- | --- |
| Can I use this? How do I get it running? | [README](../../README.md) and the runnable [minimal configuration](../../examples/minimal.toml) |
| How do I complete a task? | [User guides](../README.md), with a short example and an observable result |
| What value can I set? | Strict models and CLI help for accepted values, [full.toml](../../examples/full.toml) for examples |
| What could break if I change this? | Architecture or contracts, beside the affected boundary. Keep a reason when it prevents a concrete mistake. |
| How do we work? | Contributing for shared conventions, the testing handbook for validation, [AGENTS.md](../../AGENTS.md) for agent-specific instructions |

Give each fact one home. Link to schemas, command inventories and test expectations where they are maintained.

- Repeat a short summary or warning with a link only for immediate operation, data safety, trust or support limits.
- Resolve disagreements against current code, models, executable examples, CLI help and behavioral tests.
- Validate `full.toml` offline with its hooks. Its placeholder inputs need replacement before building.

## Writing and maintenance

### Make the next action clear

- Lead with the task. Separate prerequisites, actions and expected results.
- Give each decision its own paragraph or list item. Use a table for short comparisons and a diagram for relationships.
- Label alternative commands and give each its own code block. Group commands only when the reader should run them together.
- Put warnings before risky actions and show how to recognize success.

### Keep pages aligned

- Write in present-tense English as the maintenance reference.
- Update translations, links, examples and precautions together. Keep a language switch on paired pages.
- Use `cdh.toml` in operator commands unless demonstrating a shipped example.
- Check runnable snippets and relative links, including anchors after a rename.
- Choose stable descriptive headings and match the level of detail to the task.
- Keep one paragraph or list item per source line unless Markdown syntax requires a break.
- Document current behavior. Leave plans, chronology, review evidence, rejected alternatives and task status out of tracked documentation.
