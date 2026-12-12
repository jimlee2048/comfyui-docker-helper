# Contributing

## Set up a checkout

Use [uv](https://docs.astral.sh/uv/) for Python, dependencies, commands and builds. Choose a Python version supported by [pyproject.toml](../../pyproject.toml).

- For one sync, pass `--python` with the version to `uv sync`.
- To keep an ignored local selection, use `uv python pin`.

Run these commands from the repository root.

```bash
uv sync --locked
uv run --locked cdh --help
uv run --locked cdh host validate -f examples/minimal.toml
```

Use `uv run --locked` for checks. This detects stale metadata without modifying the pinned dependencies.

| Dependency change | Command |
| --- | --- |
| Add or remove a package | `uv add` or `uv remove` |
| Refresh the lock after manual edits | `uv lock` |
| Upgrade a specific dependency | `uv lock --upgrade-package PACKAGE` |

Review and commit declarations and lock changes together.

## Choose where to work

- Production code in `src/comfyui_docker_helper/` follows the [architecture map](architecture.md#find-the-owner-of-a-change).
- Public examples live in `examples/`.
- Tests and their fixtures live in `tests/`.
- The CI change classifier and package validators live in `tools/ci/`.
- For user guides, examples and developer documentation, follow [Writing and maintaining documentation](documentation.md).

### Platform compatibility

Support every declared Python minor on Linux x86_64 and ARM64, Windows x86_64 and macOS ARM64.

- Root CLI, shared services, configuration, rendering and host commands run on every supported host.
- Container commands run in the Linux image. Their imports and help must work on every supported host.

#### Review native behavior

- Keep platform-specific imports with their narrow owner.
- Check native behavior for filesystem, Git, Docker and process changes. POSIX modes, descriptors, signals and shell paths need platform-specific handling.
- Review [filesystem boundaries](contracts.md#filesystem-boundaries) before changing host input reads, private state or container writes.

## Write and review code

### Python conventions

- Follow the [Ruff configuration](../../pyproject.toml) for formatting and lint.
- Use English identifiers and comments, snake_case for functions and modules and PascalCase for classes.
- Keep imports at module scope unless that creates a real cycle.
- Use `pathlib.Path` and catch specific exceptions.
- Comment on intent or a surprising constraint.
- Remove obsolete options, fallbacks, unreachable code and debug output.

### Data boundaries

- Define strict, precise Pydantic models at configuration and serialization boundaries. Prefer explicit fields and discriminated unions.
- Pass only the inputs a component owns. Parent control flow should use typed fields instead of probing arbitrary child attributes.

### Dockerfiles

- Keep generated Dockerfiles readable for direct builds.
- Group related operations and keep mounts, credentials and build-only settings next to their consumer.
- Preserve order, trust scope and cache behavior when extracting helpers or combining steps.

### CLI output

- Before changing CLI output, review [stream ownership](contracts.md#output-and-logs).
- Pass safe typed facts through the owning event sink where presentation crosses modules. Keep explicit results and direct diagnostics with their owners.
- Never build messages from raw exceptions, URLs, arguments, provider payloads or secrets.

## Verify a change

Choose the scope in the [testing handbook](../../tests/README.md#choose-checks), including the documentation-only exception. Use these commands as applicable.

**Formatting and lint**

```bash
uv run --locked ruff format --check .
uv run --locked ruff check .
```

**Focused tests** (unit tests shown)

```bash
uv run --locked pytest tests/unit
```

**Full offline suite**

```bash
uv run --locked pytest
```

Validate affected examples and CLI paths directly. For packaging work, build both distributions with uv.

```bash
uv build --no-sources --force-pep517 --no-create-gitignore
```

For workflow changes, [actionlint](https://github.com/rhysd/actionlint) with [ShellCheck](https://github.com/koalaman/shellcheck) can also check embedded shell scripts.

## Submit a pull request

- Use concise English [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) subjects.
- Update affected documentation and translations with the change.
- Explain the impact, link relevant issues and list checks actually run and remaining gaps.
- Include screenshots or logs only for changed CLI output, Docker rendering or diagnostics.
