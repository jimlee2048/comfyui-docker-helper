# Contributing

## Set up a checkout

Use [uv](https://docs.astral.sh/uv/) for Python, dependencies, commands and builds. Choose any Python version supported by [pyproject.toml](../../pyproject.toml). The lockfile pins dependencies. To choose an interpreter, use `uv sync --python` with a version or `uv python pin` for an ignored local selection.

Run these commands from the repository root.

```bash
uv sync --locked
uv run --locked cdh --help
uv run --locked cdh host validate -f examples/minimal.toml
```

Use `uv run --locked` for checks so stale dependency metadata fails without changing the lock. Use `uv add` or `uv remove` for dependencies, `uv lock` after manual edits and `uv lock --upgrade-package PACKAGE` for deliberate upgrades. Review and commit declarations and lock changes together.

## Choose where to work

Use the [architecture map](architecture.md#find-the-owner-of-a-change) for production code under `src/comfyui_docker_helper/`. Public examples live in `examples/`, tests and their fixtures in `tests/`, and read-only package validators in `tools/ci/`. [Documentation guidance](README.md#maintain-documentation) covers the user and developer guides.

### Platform compatibility

Support all declared Python minors for the root CLI, shared services, configuration, rendering and host commands on Linux x86_64 and ARM64, Windows x86_64 and macOS ARM64. Container commands execute in the Linux image. Their imports and help must work on every supported host.

Keep platform-specific imports with their narrow owner. Check native behavior for filesystem, Git, Docker and process changes. POSIX modes, descriptors, signals and shell paths need platform-specific handling. Review [filesystem boundaries](contracts.md#filesystem-boundaries) before changing host input reads, private state or container writes.

## Write and review code

- Follow the [Ruff configuration](../../pyproject.toml) for formatting and lint. Use English identifiers and comments, snake_case for functions and modules and PascalCase for classes. Keep imports at module scope unless that creates a real cycle.
- Use `pathlib.Path` and catch specific exceptions. Comment on intent or a surprising constraint. Remove obsolete options, fallbacks, unreachable code and debug output.
- Define strict, precise Pydantic models at configuration and serialization boundaries. Prefer explicit fields and discriminated unions. Pass only the inputs a component owns. Parent control flow should use typed fields instead of probing arbitrary child attributes.
- Keep generated Dockerfiles readable for direct builds. Group related operations and keep mounts, credentials and build-only settings next to their consumer. Preserve order, trust scope and cache behavior when extracting helpers or combining steps.
- Before changing CLI output, review [stream ownership](contracts.md#output-and-logs). Pass safe typed facts through the owning event sink where presentation crosses modules. Keep explicit results and direct diagnostics with their owners. Never build messages from raw exceptions, URLs, arguments, provider payloads or secrets.

## Verify a change

Choose the scope in the [testing handbook](../../tests/README.md#choose-checks), including the documentation-only exception. Use these commands as applicable.

```bash
uv run --locked ruff format --check .
uv run --locked ruff check .
uv run --locked pytest tests/unit
uv run --locked pytest
```

Validate affected examples and CLI paths directly. For packaging work, build both distributions with uv.

```bash
uv build --no-sources --force-pep517 --no-create-gitignore
```

For workflow changes, [actionlint](https://github.com/rhysd/actionlint) with [ShellCheck](https://github.com/koalaman/shellcheck) can also check embedded shell scripts.

## Submit a pull request

Use concise English [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) subjects. Update affected documentation and translations with the change. Explain the impact, link relevant issues and list checks actually run and remaining gaps. Include screenshots or logs only for changed CLI output, Docker rendering or diagnostics.
