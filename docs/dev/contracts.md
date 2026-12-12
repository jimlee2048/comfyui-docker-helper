# Cross-module contracts

Use the [architecture map](architecture.md#find-the-owner-of-a-change) to locate a change. These constraints matter when a change looks correct within one component but can break a guarantee in another.

## Build artifacts

Keep user intent, resolved inputs, execution and observations separate.

For example, a package observed in an image might have been installed by a hook. Feeding that observation into resolution would silently turn a side effect into a requested dependency.

| Artifact | Role | Identity |
| --- | --- | --- |
| [Request graph](../../src/comfyui_docker_helper/config/planning/request.py) | Immutable in-memory input to reconciliation and planning | Target-specific requests with marker text |
| [Lock](../../src/comfyui_docker_helper/config/planning/canonical_lock.py) | Reusable host results matched to requests | Resolved inputs and opted-in tree digests |
| [BuildPlan](../../src/comfyui_docker_helper/config/planning/build_plan.py) | Instructions and full inventories for image steps | Configuration and lock digests |
| [Manifest](../../src/comfyui_docker_helper/config/evidence/manifest.py) | Final verified observations | Configuration, lock and plan digests |

### Resolve and publish

- Resolve only active requirements. Keep the lock outside Docker input.
- Build the plan from matching requests, the accepted lock and admitted local inputs. Reject missing, extra or inconsistent inputs.
- Publish the manifest after all mutations and required checks. Omit unverified content identities.

### Reuse or acquire inputs

- The [resolver](../../src/comfyui_docker_helper/config/planning/resolver.py) chooses whether to reuse or acquire inputs.
- The host chooses whether to publish, compare or preview.

Keeping these decisions independent explains why a no-write check can contact a provider. See [lock modes](../user/build-and-lock.md#reuse-or-update-a-lock).

### Interpret verification results

Validate immutable inputs before use. Verify installed state independently after the last mutation.

- A direct package version cannot identify every transitive dependency or the bytes behind a moving URL.
- A Git commit identifies the checkout and its gitlinks, while Registry identity covers the resource and version.
- A hook digest identifies script bytes.

None of these proves the effects of trusted code or the health of a deployment.

## Filesystem boundaries

### Read cooperative sources

Host files, local nodes, hooks and secret sources assume a cooperative writer.

- Reject observed links, junctions, reparse points, special files and unsafe path components. Reject Windows namespaces and remote paths where these checks cannot be made.
- Open leaves without following links. Derive kind, size, limits and content from the opened descriptor or handle.
- Stream large files. Report close errors without hiding earlier failures.

Admit each selected source once per preparation attempt.

- Keep host locators and filtering objects in memory. Reuse the resulting inventory for planning and materialization.
- Recheck paths and kinds around acquisition. Unlocked planning can finish before full readability is known.

#### Select tree contents

- Public file trees include hidden and empty directories. Preserve spelling and case.
- Treat hardlinks as independent files.
- Only local nodes apply root `.dockerignore` rules.
- Freeze the rule bytes and selection, include the rule file itself and fail if its presence or bytes change.
- Check the prepared snapshot without filtering it a second time.

Never infer hostile-writer isolation from these checks. Container placement, executable admission and private state have stronger requirements.

### Protect private state

- Create private directories and files with POSIX modes `0700` and `0600`.
- On Windows restrict the DACL to the current user and SYSTEM at creation. Verify object and ACL through the same handle.
- Keep the native descriptor lock for cross-process coordination and clean up only objects whose identities still match.

### Publish a context

- The [host service](../../src/comfyui_docker_helper/host/context/service.py) owns staging, publication and cleanup.
- The [materializer](../../src/comfyui_docker_helper/rendering/final_materializer.py) fills a fresh private stage from the accepted plan, verified wheel and admitted inputs.

#### Acquire independent files

- Acquire independent copies or copy-on-write clones. Only classified clone unavailability permits `auto` to fall back.
- Never retry by deleting an existing destination.
- On macOS, avoid inheriting immutable or append-only flags that prevent cleanup.

#### Verify the stage

- For locked content, hash the copied stream or the acquired clone.
- Compare structure and deterministic POSIX modes where applicable. Windows mode bits cannot stand in for image permissions.
- Explicit `--check` also compares unlocked bytes without creating another full copy.

#### Publish or restore

- Publish a complete stage by rename. Replace only a marked context.
- Move the previous directory to a unique backup first and attempt restoration on failure.
- Interruption can leave only the backup. Never build from partial output.

#### Use the context in Docker

- The Dockerfile takes its instructions from the plan. Exclude the ownership marker and lock.
- Mount the plan read-only for each consuming instruction.
- [Admission](../../src/comfyui_docker_helper/container/build/admission.py) verifies file shape and expected digest before passing a typed subset to the helper.
- Keep tags, output selection, external caches and SSH forwarding outside image identity.

### Preserve tree overlays

Check existing destination ancestors and members **before** `COPY --link`. A new layer can hide a conflicting link or file and make a later check miss it.

- Reject mapped `.wh.` prefixes and `.cdh-staging` components to protect image layers and transfer staging.
- Escape literal destination names against Dockerfile expansion.
- Create empty roots and normalize selected directories to `0755` and files to `0644`. Keep unrelated lower-layer entries intact.
- The final observer checks the selected tree against the plan and hashes content only when locked. Report compact evidence for that tree without claiming the entire destination.

## Package sources

The root and [release projection](../../src/comfyui_docker_helper/resources/release-projection/pyproject.toml) share package metadata, including the inline PyPI description. The projection supplies the isolated wheel build without needing the repository README.

Bind the exact wheel by version and digest and take its workspace profile from that wheel.

- Keep the build backend pin separate from the selected uv image. The latter supplies resolution and image tools.
- Docker Engine resolves descriptors with its own registry settings. CLI-backed operations materialize images, run resolvers and invoke Buildx.
- Transport and cache settings stay out of package identity.

### Choose Python

- The package Python range defines supported minors. The [ledger](../../src/comfyui_docker_helper/exact_ledger.py) supplies the default patch.
- Resolve and verify the selected CPython artifact for the target and exact uv descriptor.
- Acceptance profiles sample supported configurations and must not narrow that range.

### Isolate application and tool environments

- Check repository, commit, support-floor ancestry and requirement snapshots before changing the application.
- Install the verified ComfyUI checkout directly into its own environment. Manager and its `cm-cli` must match that checkout.
- Isolate cdh, comfy-cli and each user tool so application changes leave the control tool usable. Reject command collisions.

### Preserve the PyTorch group

- Resolve active configured members and protected checkout requirements together.
- Use the CUDA index for index-backed members. Falling back to the ordinary index can change the compute backend.
- Keep permitted direct references on their declared sources.
- Keep exact group constraints during later runtime and isolated builds, including node and Manager installation.
- Apply torch-specific setuptools compatibility to runtime constraints only.

### Control package sources

- Use the ordinary Python index for generic transitive packages.
- Only user package declarations can introduce permitted direct URLs.
- Keep source switches, direct references and installer options out of admitted checkout and node requirements.
- Public package URLs can reach image history.

The [application installer](../../src/comfyui_docker_helper/container/build/application.py) admits reviewed proxy and toolchain values.

- Keep interpreter, indexes, constraints, cache and link policy under command control. Ambient pip, uv, Python or path settings must not override them.
- Node installers can see both planned indexes.
- Keep this subprocess environment distinct from persistent Docker settings, Git operations and trusted hooks.

## Node installation

Install in declaration order and stop at the first failure. Distinguish completed nodes, the current target and future targets that must still be absent.

- **Git** — Run pre-clone hooks before exclusive target creation. Verify the exact commit and recursive submodules before pre-install hooks.
- **Local** — Copy the selected inventory into an exclusive target. Prove locked content during transfer.
  - Later hooks may patch it, so final evidence covers the contained target root and original input identity.
- **Registry** — Use the verified application `cm-cli`.
  - Check normalized project identity and version after installation. A zero exit alone cannot prove that the requested node was installed.

### Track installation state

- Exclude a Git or local target from Registry scans only after source verification. Add it to the installed set only after success.
- Recheck affected application, Manager and target assumptions after mutations. Final observation remains independent.

### Run installation hooks

- Run pre-install hooks before reading optional root requirements and `install.py`, and post-install hooks only after success.
- Authenticate baked build hooks at execution and run the verified bytes.
- Later file overlays do not repeat installation. See [hook order](../user/configuration.md#run-build-hooks).

## Credentials

A [credential route](../user/credentials.md) controls when cdh supplies credentials. Every trusted installer or hook in the same instruction can use them.

### Host session

- The [host session](../../src/comfyui_docker_helper/host/credentials/session.py) reads each logical source lazily once per command.
- Preserve POSIX environment bytes and encode Windows text as UTF-8.
- Validate the same snapshot separately for each consumer.
- Protect temporary files until cleanup, including handled failures and interrupts.

### Git and SSH

- Use a fixed, noninteractive Git helper with inherited helpers reset and path matching enabled for root and recursive operations.
- Git owns rewrites and redirects.
- SSH forwarding uses optional agent and trust mounts with strict host-key checks.

### Build mounts

- Bind only the required instruction's mounts under stable IDs. For direct Git and HTTPX respectively, include all secrets referenced by the applicable effective routes.
- Keep shell quoting separate from Buildx CSV encoding.

### Download requests

- HTTPX reselects the longest matching route on every request, including redirects. Remove the prior cdh token when leaving its scope.
- Reject protected aria2 requests before transport.

### Public metadata

- Only safe route metadata and logical names belong in build inputs.
- Keep values, source locators, generated authorization and value hashes out of serialized artifacts, arguments, URLs, diagnostics and cache keys.
- Rotation alone cannot force a cached instruction to execute.

## Download recovery

- Build and runtime orchestrators own ordering, retries, cancellation and failure policy.
- The [transfer core](../../src/comfyui_docker_helper/container/transfer/core.py) owns target admission, staging, verification, placement and cleanup.
- HTTPX writes to its sink. aria2 needs an anchored directory and name, with no isolation from malicious peers sharing the UID.

A rename commits the replacement. Failures after rename may leave the complete new file in place.

- Containment, permission, identity, persistence and durability failures must stop the operation even under `continue`.
- Only a trusted checksum establishes expected content. See [overwrite decisions](../user/downloads.md#replace-an-existing-file).

### Recovery state

The [state store](../../src/comfyui_docker_helper/container/runtime/state.py) records only what [reconciliation](../../src/comfyui_docker_helper/container/runtime/files/reconciliation.py) needs to resume safely.

- Use exact state-backed identities for cleanup. Keep completed files when configuration changes.
- Stop on invalid state or persistence failure.
- One active writer owns the state, staging namespaces and targets. The run ID connects synchronous and asynchronous work within a generation and cannot coordinate replicas.

## Configuration lifetimes

| Lifetime | What cdh reads | When |
| --- | --- | --- |
| Image | HTTP file defaults and verified hooks | Image build |
| Container | Startup environment and logging settings | Once at container startup |
| Application | Baked and mounted settings | Each application start or restart |
| Request | Runtime download secrets from deployment sources | On first use per application generation |

- Keep local source paths, host credentials and downloader routes on the host. Mounted hooks remain independent, trusted deployment inputs.
- [Serve](../../src/comfyui_docker_helper/container/runtime/serve.py) admits logging and the initial application from one snapshot. Recording settings stay fixed across application restarts.
- [Configuration](../../src/comfyui_docker_helper/config/runtime/config.py) validates the full result even when valid log changes are deferred. Warn for known build-only fields and fail on unknown fields.
- Cache each secret value or safe acquisition failure for one generation. Credential changes leave completed files valid.

### Runtime secret files

- Runtime secret files may follow deployment-managed projections to regular files. Apply the same bounded read as on the host.
- Acquisition failures are local, never retryable HTTP responses.
- Preserve earlier attempt evidence if a redirect triggers acquisition.

### SSH sessions

- SSH sessions receive the startup environment except connection-owned `TERM` and `SSH_AUTH_SOCK`. Preserve representable values exactly.
- Keep passwords on stdin.
- Use one private generated sshd configuration per generation, retain it through child exit and remove it by identity.
- Generate host keys at runtime.
- The static workspace profile applies only to login shells that read it.

## Process ownership

- Tini forwards signals and reaps orphans.
- Its direct child, the cdh controller, owns the private control endpoint, status and log broker for the container lifetime.
- Require same-UID clients and bounded typed frames. A disconnected or rejected client cannot take ownership or cancel an accepted operation.

### Restart requests

The [controller](../../src/comfyui_docker_helper/container/runtime/controller.py) arbitrates requests. The main [lifecycle](../../src/comfyui_docker_helper/container/runtime/lifecycle.py) thread alone replaces applications.

- Reject concurrent restarts.
- After acceptance, stop and reap owned work before admitting a successor.
- Failure during shutdown prevents replacement.
- Startup failure cleans up the new work without running its stop hooks. Both failures end the container with a nonzero result.

### Shutdown

- Start one monotonic deadline at restart acceptance or the first external stop. A stop during restart takes precedence and inherits that deadline.
- A repeated external signal forces shutdown.
- Cancel downloads and SSH, then run ordered stop hooks while ComfyUI is available.
- Signal the application and wait for owned children.
- Component deadlines can shorten the remaining allowance. Never renew it during cleanup.
- Natural application exit preserves the result, cleans up auxiliary work and skips signal-only stop hooks.
- Disabling the outer deadline leaves component and orchestrator limits intact.

### Hooks and SSH

- Run baked hooks before mounted ones in each phase. Reject unsafe files and sort direct scripts within each source.
- Only post-start hooks require the readiness probe. It establishes API availability for those hooks.
- A credentialed SSH startup failure aborts admission, while a later sshd exit only warns.

Release a hook's process group when its leader is reaped. Later signaling can target a reused identity.

A background service needs its own paired stop hook. See [shutdown behavior](../user/runtime.md#signals-and-shutdown).

## Output and logs

### CLI streams

- Presenters filter optional detail and lay out typed facts.
- Keep explicit results on stdout and cdh diagnostics and progress on stderr. Check each stream's capabilities independently.
- Stop transient output before forwarding BuildKit lines on stdout.
- Preserve inherited child bytes and streams. Raw external output can contain secrets.

### Container log capture

- Write original container streams before publishing copies.
- A slow client or disk must never block primary output under the publication lock.
- The [broker](../../src/comfyui_docker_helper/container/runtime/logging.py) survives application replacement because descendants can keep writing to inherited descriptors.

- Bound memory, writer queues, readers and metadata independently.
- Protect storage with a single writer, private paths and identity checks.
- On recording failure, warn and keep memory and live output available for the controller lifetime.

### Replay and follow

- Subscribe before replaying fixed history ranges. Deduplicate disk and memory overlap.
- Count lines by LF without decoding raw bytes. Gaps cannot join fragments.
- An incomplete replay fails before follow mode.
- Require explicit completion for replay and live delivery. EOF alone cannot prove completion.
- Client interruption stays local.
- Clip capture, writer, broker and control teardown to the shared shutdown budget. Forced shutdown can lose pending output.
