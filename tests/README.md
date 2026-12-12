# Testing

[Set up the checkout](../docs/dev/contributing.md#set-up-a-checkout) with uv. The default suite runs offline. Tests that need external resources may be collected but skip unless every required cost is authorized.

## Choose checks

| Change | What to verify |
| --- | --- |
| Only prose, comments or agent guidance, with no execution or build impact | Review content, links and rule consistency. Validate changed commands and runnable examples at the narrowest relevant boundary. Skip package builds and the offline suite. |
| Code, executable configuration, build inputs or test infrastructure | Start with focused tests, cover adjacent integration paths, then run the full offline suite before handoff. Apply [native coverage](#platform-coverage). |
| Provider, image, runtime or hardware behavior | Add relevant [live checks](#cost-authorization) when the change affects that boundary. Reserve clean-cache rebuilds and full GPU matrices for changes that own those risks or a cumulative release gate. |

Select by behavior. An executable change inside an example still needs the corresponding checks. Once checks pass, repeat or expand them only for new changes, failures or unresolved concerns. Report actual commands and gaps.

## Place a test

Use `test_*.py` and the narrowest layer that exercises the contract.

- [Unit](unit/) covers isolated business rules, validation, serialization, protocol and trust boundaries.
- [Integration](integration/) crosses local boundaries such as CLI, rendering, subprocesses, real Unix sockets, inherited descriptors, controlling terminals or filesystems. These local boundaries alone require no external-cost flags.
- [Smoke](smoke/) exercises live providers and images. Keep public test inputs in [fixtures](fixtures/) and shared helpers at the tests root.

For unit and integration tests, choose by the behavior executed. Split files only when they exercise multiple owners.

| Directory | Behavior |
| --- | --- |
| `host/` | Root CLI, shared models, rendering, host orchestration and adapters, ordinary package metadata, imports and host wheel builds |
| `container/` | Execution inside the Linux image |
| `distribution/` | Canonical Linux sdist, archive verification and byte identity |
| `support/` | Pytest authorization, acceptance catalog and framework rules |

Protect current behavior. Remove checks that only prove retired features are absent. Label temporary development tests in a comment and remove them before completing the change.

- **CLI** — Check semantic events, detail filtering, stream choice, terminal capabilities and teardown. Use fake clocks for cadence and representative real streams for integration. Keep decoration and complete wording out of snapshots.
- **Renderer** — Check operations, order, mounts, environments and credential scopes. Reserve byte comparisons for explicit identity or compatibility contracts. Avoid whole-Dockerfile snapshots and assertions on formatting.
- **Large or sensitive inputs** — Give cases short stable IDs and build payloads in the test body. IDs reach process state and CI logs. Report safe labels, sizes, digests or fixed safe samples on failure. [Collection policy](conftest.py) enforces the ID length limit.

## Platform coverage

The [CI matrix](../.github/workflows/ci.yml) defines required interpreters, native architectures and wheel checks. Linux x86_64 runs the full offline suite on every supported minor. Windows x86_64, macOS ARM64 and Linux ARM64 select only host directories **before collection**.

```bash
uv run --locked pytest
uv run --locked pytest tests/unit/host tests/integration/host
```

Use the applicable command on the native platform. Keep portable host tests unmarked. Use built-in `skipif` for the narrowest capability-dependent case, or a whole module only if every case requires that platform. Cost markers cannot prevent imports at collection time. Avoid a second platform inventory.

Test Win32 paths, ACLs, locking, Git and processes on Windows. Mock adapters check arguments and errors only. Docker Desktop, remote endpoints, SSH forwarding and GPU behavior require their own evidence. Keep [cooperative source reads](../docs/dev/contracts.md#read-cooperative-sources) separate from container containment. Avoid hostile source mutation races, timing assertions, stress loops and extra platform combinations for that cooperative contract.

## Cost authorization

Each cost marker requires its matching option. Grant only the costs needed for the selected tests. Classification markers (`unit`, `smoke` and `acceptance`) grant none.

| Marker | Option | Resource |
| --- | --- | --- |
| `network` | `--run-network` | External providers |
| `docker` | `--run-docker` | Docker daemon and images |
| `gpu` | `--run-gpu` | Local GPU and driver |
| `slow` | `--run-slow` | Long execution |

Use a matching lock without Docker unless testing acquisition or resolution. The live Python-group resolver uses the local default Linux x86_64 Docker baseline and requires both Docker and network authorization.

```bash
uv run --locked pytest tests/smoke/test_python_group_resolver_live.py --run-network --run-docker
```

Use dedicated tags, containers, contexts and logs. Record exact image IDs and retain relevant evidence until review. Remove only resources created by the run. Keep credentials out of fixtures and logs.

## Acceptance scenarios

The [scenario catalog](acceptance_scenarios.py) defines each release input, profile, probe set and cost. The referenced TOML files define configuration. Report moving-input canaries separately from release results.

1. Select one or more release IDs with repeatable `--acceptance-scenario`. Supply every selected image and context variable. Missing inputs fail the run.
2. Render each context once and build its image once. Reuse both across probes. Each release image needs a real GPU functional probe. Give devices only to that probe.
3. Authorize all declared costs. This example selects one release scenario with its image and context.

```bash
CDH_APPLICATION_ZERO_IMAGE=example/image:tag \
CDH_APPLICATION_ZERO_CONTEXT=/path/to/rendered-context \
  uv run --locked pytest tests/smoke/test_application_acceptance_live.py \
  --acceptance-scenario py313-zero \
  --run-network --run-docker --run-gpu --run-slow
```

### Lifecycle changes

Reuse one current image from the formal renderer. Set `CDH_LIFECYCLE_CONTEXT` and `CDH_LIFECYCLE_IMAGE` to its matching context and image. Run the [lifecycle suite](smoke/test_lifecycle_shutdown_live.py) with `--run-docker --run-slow`. It supplies deterministic programs and hooks through mounts.

Require direct evidence of managed child reap, graceful service shutdown and orphan reap. Container exit alone cannot establish those outcomes. Keep the release matrix focused on basic topology, default SIGTERM and ordinary shutdown.
