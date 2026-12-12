# Repository agent instructions

## Required reading

Read each guide in full when its trigger first applies. Follow it and reuse the reading while it remains in context and the file is unchanged.

| Before | Read |
| --- | --- |
| Any project work | [Contributing](docs/dev/contributing.md) |
| Selecting, adding, changing or running tests | [Testing](tests/README.md) |
| Changing tracked documentation | [Writing and maintaining documentation](docs/dev/documentation.md) |

Load the relevant skills available in the runtime.

For upstream integration work, consult the corresponding references.

- [ComfyUI](https://github.com/Comfy-Org/ComfyUI)
- [comfy-cli](https://github.com/Comfy-Org/comfy-cli)
- [ComfyUI-Manager](https://github.com/Comfy-Org/ComfyUI-Manager)
- [Comfy Registry](https://registry.comfy.org/)

## Workdesk

Use a workdesk for complex work needing durable discussion, planning or handoff. Simple questions, read-only reviews and small local fixes need one only on request.

Keep records under the ignored `docs/workdesk/` and never commit them. Keep plans, milestones and status out of product copy, examples, code comments and long-lived docs.

- Inspect an existing workdesk's structure and relevant neighboring documents once before use.
- Create only the phase directories needed, when the phase starts.
- Choose each file's purpose and location before creating it.

### Phase directories

- `01-discussion/` holds evidence, open questions and decisions.
- `02-plan/` holds accepted implementation plans.
- `03-progress/` holds status, validation evidence and handoff records.

Follow the user's discussion and approval boundaries. A workdesk adds no approval step.

## Coordinate work

Keep one active plan and one implementation task per worktree.

Independent investigation, review and verification for that task may run in parallel when useful and supported. Avoid overlapping edits and concurrent work on other plan tasks.

- Give delegated work time to finish.
- Continue independent work or wait without duplicating work or demanding immediate reports.
- Adjust or stop delegation on cancellation, scope change, incorrect work, a stall or termination.

When verification requires real browser interaction, use the preferred available tool and delegate to a new sub-agent when possible.

## Codex

Use elevated execution for Docker CLI commands, commands that may access a local GPU and commands that write Git state.

Use the first available browser tool in this order. No installation is required.

1. [Chrome](plugin://chrome@openai-bundled)
2. [In-App Browser](plugin://browser@openai-bundled)
3. `chrome-devtools` MCP
4. `playwright-cli`
