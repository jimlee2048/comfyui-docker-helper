# Testing

[Set up the checkout](../docs/dev/contributing.md#set-up-a-checkout) with uv.

The default suite runs offline. Tests that need external resources may be collected but skip unless every required cost is authorized.

## Choose checks

### Documentation and comments

For changes limited to prose, comments or agent guidance with no execution or build impact, skip package builds and the offline suite.

- Review content, links and rule consistency.
- Test executable examples through their public interfaces. Avoid assertions about specific wording in Markdown guides.
- Validate changed commands and runnable examples at the narrowest relevant boundary.

### Code, executable configuration, build inputs and test infrastructure

1. Run focused tests for the change.
2. Cover adjacent integration paths.
3. Run the full offline suite before handoff, following [native coverage](#platform-coverage).

Add relevant [live checks](#cost-authorization) for provider, image, runtime or hardware changes. Reserve clean-cache rebuilds and full GPU matrices for changes that own those risks or a cumulative release gate.

Select by behavior. An executable change inside an example still needs the corresponding checks.

Once checks pass, repeat or expand them only for new changes, failures or unresolved concerns. Report actual commands and gaps.

## Place a test

Use `test_*.py` and the narrowest layer that exercises the contract.

- [Unit](unit/) covers isolated business rules, validation, serialization, protocol and trust boundaries.
- [Integration](integration/) crosses local boundaries without external-cost flags.
  - Exercise CLI, rendering and subprocess interactions here.
  - Real Unix sockets, inherited descriptors, controlling terminals and local filesystems also belong here.
- [Smoke](smoke/) exercises live providers and images. Keep public test inputs in [fixtures](fixtures/) and shared helpers at the tests root.

For unit and integration tests, choose by the behavior executed. Split files only when they exercise multiple owners.

| Directory | Behavior |
| --- | --- |
| `host/` | Root CLI, shared models, rendering, host orchestration and adapters, ordinary package metadata, imports and host wheel builds |
| `container/` | Execution inside the Linux image |
| `distribution/` | Canonical Linux sdist, archive verification and byte identity |
| `support/` | Pytest authorization, acceptance catalog and CI check selection |

### Choose assertions

- Protect current behavior. Remove checks that only prove retired features are absent.
- Label temporary development tests in a comment and remove them before completing the change.

### CLI output

- **CLI** — Check semantic events, detail filtering, stream choice, terminal capabilities and teardown.
- Use fake clocks for cadence and representative real streams for integration.
- Keep decoration and complete wording out of snapshots.

### Rendered builds

- **Renderer** — Check operations, order, mounts, environments and credential scopes.
- Reserve byte comparisons for explicit identity or compatibility contracts.
- Avoid whole-Dockerfile snapshots and assertions on formatting.

### Large or sensitive inputs

- **Large or sensitive inputs** — Give cases short stable IDs and build payloads in the test body. IDs reach process state and CI logs.
- Report safe labels, sizes, digests or fixed safe samples on failure.
- [Collection policy](conftest.py) enforces the ID length limit.

## Platform coverage

For pull requests and `main` pushes limited to [recognized documentation paths](../tools/ci/classify_changes.py), only change classification and `CI / Required` run.

All other changes, including edits to example TOML comments, use full CI. Manual runs and empty or unavailable diffs also select full CI.

The [CI matrix](../.github/workflows/ci.yml) defines required interpreters, native architectures and wheel checks.

**Linux x86_64** runs the full offline suite on each supported Python minor.

```bash
uv run --locked pytest
```

**Windows x86_64, macOS ARM64 and Linux ARM64** select only host directories **before collection**.

```bash
uv run --locked pytest tests/unit/host tests/integration/host
```

- Use the applicable command on the native platform.
- Keep portable host tests unmarked.
- Use built-in `skipif` for the narrowest capability-dependent case, or a whole module only if every case requires that platform.
- Cost markers cannot prevent imports at collection time. Avoid a second platform inventory.

- Test Win32 paths, ACLs, locking, Git and processes on Windows. Mock adapters check arguments and errors only.
- Docker Desktop, remote endpoints, SSH forwarding and GPU behavior require their own evidence.
- Keep [cooperative source reads](../docs/dev/contracts.md#read-cooperative-sources) separate from container containment. Avoid hostile source mutation races, timing assertions, stress loops and extra platform combinations for that cooperative contract.

## Cost authorization

Grant only the costs required by the selected tests, using the corresponding options below. Classification markers (`unit`, `smoke` and `acceptance`) grant none.

| Marker | Option | Resource |
| --- | --- | --- |
| `network` | `--run-network` | External providers |
| `docker` | `--run-docker` | Docker daemon and images |
| `gpu` | `--run-gpu` | Local GPU and driver |
| `slow` | `--run-slow` | Long execution |

Use a matching lock without Docker unless testing acquisition or resolution.

The live Python-group resolver uses the local default Linux x86_64 Docker baseline and requires both Docker and network authorization.

```bash
uv run --locked pytest tests/smoke/test_python_group_resolver_live.py --run-network --run-docker
```

- Use dedicated tags, containers, contexts and logs.
- Record exact image IDs and retain relevant evidence until review.
- Remove only resources created by the run.
- Keep credentials out of fixtures and logs.

## Acceptance scenarios

The [scenario catalog](acceptance_scenarios.py) defines each release input, profile, probe set and cost. The referenced TOML files define configuration.

Report moving-input canaries separately from release results.

1. Select release IDs by repeating `--acceptance-scenario`.
2. Render each context once and build each image once. Reuse both across probes.
3. Supply the image and context variables for every selection. Missing inputs fail the run.
4. Authorize all declared costs.
5. Run a real GPU functional probe for each release image. Give devices only to that probe.

This example selects one release scenario with its image and context.

```bash
CDH_APPLICATION_ZERO_IMAGE=example/image:tag \
CDH_APPLICATION_ZERO_CONTEXT=/path/to/rendered-context \
  uv run --locked pytest tests/smoke/test_application_acceptance_live.py \
  --acceptance-scenario py313-zero \
  --run-network --run-docker --run-gpu --run-slow
```

### Lifecycle changes

1. Reuse one current image from the formal renderer.
2. Set `CDH_LIFECYCLE_CONTEXT` and `CDH_LIFECYCLE_IMAGE` to the matching context and image.
3. Run the [lifecycle suite](smoke/test_lifecycle_shutdown_live.py) with `--run-docker --run-slow`.

The suite supplies deterministic programs and hooks through mounts.

Require direct evidence of managed child reap, graceful service shutdown and orphan reap. Container exit alone cannot establish those outcomes.

Keep the release matrix focused on basic topology, default SIGTERM and ordinary shutdown.
