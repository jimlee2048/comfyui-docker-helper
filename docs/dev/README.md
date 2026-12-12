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
| What value can I set? | Check the strict models and CLI help. Use [full.toml](../../examples/full.toml) as an annotated reference that validates offline with its hooks. It includes placeholder inputs. |
| What could break if I change this? | Architecture or contracts, beside the affected boundary. Keep a reason when it prevents a concrete mistake. |
| How do we work? | Contributing for shared conventions, the testing handbook for validation, [AGENTS.md](../../AGENTS.md) for agent-specific instructions |

Give each fact one home. Link to it instead of maintaining parallel schemas, command inventories or test expectations. Repeat only a short summary or warning with a link when needed for immediate operation, data safety, trust or support limits. Resolve disagreements against current code, models, executable examples, CLI help and behavioral tests.

## Writing and maintenance

- Lead with the task. Give steps in order, put warnings before risky actions and show how to recognize success. Use tables for choices and diagrams for relationships.
- Use present-tense English as the maintenance reference. Update affected translations together, including links, examples and precautions. Keep a language switch on paired pages.
- Use `cdh.toml` in operator commands unless demonstrating a shipped example. Check runnable snippets and relative links, including anchors after a rename.
- Keep one paragraph or list item per source line unless Markdown syntax requires a break. Use stable descriptive headings. Choose length by what the reader needs.
- Document current behavior. Leave plans, chronology, review evidence, rejected alternatives and task status out of tracked documentation.
