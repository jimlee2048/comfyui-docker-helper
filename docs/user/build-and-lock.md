# Build and lock images

English | [简体中文](build-and-lock.zh-CN.md)

For a [first build](../../README.md#quick-start), use `cdh host build`. It prepares a directory of Docker inputs (the **build context**) and calls Buildx.

```mermaid
flowchart LR
    config["cdh.toml"] -->|Prepare context| context[".cdh/build/current/"]
    context -->|Buildx| image["my-comfy:dev"]
```

To inspect, compare or move the context before building, run `cdh host render`. It stops after preparing the directory.

By default, cdh creates `.cdh/build/current/` under your working directory. Two files explain how the image is built.

- `Dockerfile` contains the instructions Buildx runs to build the image.
- `config.lock.toml` records the selected inputs.

Keep the **entire directory** to rebuild with `--locked`. For independent configurations, give each its own `--context-dir`.

## Reuse or update a lock

Both commands support the first three modes. Use `host render` for checks and previews.

| Need | Mode | Result |
| --- | --- | --- |
| Build after editing configuration | Default | Reuse unchanged inputs and update the context and lock for additions, changes and removals |
| Reuse a matching context | `--locked` | Fail on mismatch and keep the context and lock intact |
| Refresh moving selections | `--upgrade-lock` | Resolve moving selections again, retain unchanged exact selections, write the updated lock/context |
| Check whether a context matches | `--check` | Compare structure and local bytes without publishing changes |
| Preview preparation | `--dry-run` | Show the plan and output choices without publishing changes |

### Check an existing context

```bash
cdh host render -f cdh.toml -o .cdh/build/current --check
```

`--check` compares all local file contents, including unlocked files. Run it on its own.

Checks and previews may contact providers or use Docker to resolve missing inputs.

### Rebuild with the same lock

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load --locked
```

- `--locked` checks the directory structure and verifies only the content you chose to lock.
- Resolution stays offline. Buildx may still download dependencies.

To preview the result, use `render --dry-run` with either `--locked` or `--upgrade-lock`. The two lock modes are mutually exclusive.

If cdh reports an invalid lock, remove that lock and regenerate it.

### What a lock does and does not preserve

The lock records direct inputs such as resolved versions, Git commits and local content you chose to lock.

**Direct package URLs** have two limits.

- The lock records the request and resolved top-level version. It cannot verify artifact bytes or the actual VCS commit fetched.
- `--upgrade-lock` resolves the URL again even if it contains a version or commit.

Transitive dependencies, hooks, installers and deployment changes can produce different results with the same lock. The final `/opt/cdh/build/manifest.json` records the checks performed after construction.

## Publish an image

Use `--load` for local Docker. To publish with `--push`, sign in to the registry and replace the example address below.

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push
```

A `-t` list replaces `[build].tags` as a whole. Use these expressions in the tag portion of the image name.

| Expression | Value |
| --- | --- |
| `${{ comfyui.release }}` | Release without `v`. Requires a release selection |
| `${{ comfyui.commit }}` | Full commit |
| `${{ comfyui.commit.prefix(n) }}` | First 12–40 commit characters |

- Without an explicit tag, Docker uses `latest`. Each resolved destination must be unique.
- Changing tags or switching between `--load` and `--push` preserves image content and context validity.
- If a multi-tag push fails, check the registry for tags already published.

### Share a build cache

Use `--cache-from` to read a cache and `--cache-to` to write one.

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push \
  --cache-from "type=registry,ref=registry.example.com/cache/my-comfy:build" \
  --cache-to "type=registry,ref=registry.example.com/cache/my-comfy:build,mode=max"
```

You can use either option alone. Check which backends your Docker builder supports.

Authenticate through Docker or the cache backend. Keep credentials out of option values.

## Build a prepared directory

### Prepare the directory on the source machine

If you still have the directory from `host build`, you can skip this command.

```bash
cdh host render -f cdh.toml -o .cdh/build/current
```

`--overwrite` only replaces a valid cdh context. cdh prepares the replacement before switching directories.

If interrupted, the output may be missing and the old directory may be in a sibling backup. Save any reported backup for recovery before retrying.

### Copy and build

1. Copy the **entire directory**, including hidden files, to the builder.
2. Restrict access to the directory and cache. Both can contain local files and scripts.
3. For public inputs, run the following from the parent of `.cdh` on the builder.

If local sources change, render and copy again before building.

```bash
docker buildx build --load -t my-comfy:dev .cdh/build/current
```

### Supply private credentials to Buildx

Prefer [cdh credential handling](credentials.md) for private sources. If you call Buildx directly, supply and clean up the mounts listed in the generated Dockerfile.

**Git over HTTPS** — This example supplies `github_pat` from the environment.

```bash
docker buildx build \
  --secret "type=env,id=cdh-git-credential-github_pat,env=CDH_GITHUB_PAT" \
  --load -t my-comfy:dev .cdh/build/current
```

**File downloads** use file-backed mounts named `cdh-downloader-credential-<name>`. Keep tokens out of build arguments and the build context.

**Git over SSH** can coexist with HTTPS. Add these options to the build command.

- `--ssh default` forwards the default agent.
- Supply the required trust files with `--secret`. Check the Dockerfile for supported IDs and omit files that do not exist.

For example, in a POSIX shell, add this option for the user's known-hosts file.

```text
--secret "type=file,id=cdh-ssh-known-hosts-user,src=$HOME/.ssh/known_hosts"
```

## Build hosts

Docker Engine must run Linux `amd64` containers to resolve inputs. Buildx must be able to build Linux `amd64` images.

- **ARM** — Use emulation or an amd64 Engine endpoint. Selecting a remote Buildx builder alone leaves the Engine unchanged.
- **Windows** — Use Docker Desktop in Linux container mode or an equivalent endpoint. Install Git for Windows for Git sources.

### Output detail and streams

Put detail options before `host`, for example `cdh -v host validate -f cdh.toml`.

| Option | Effect |
| --- | --- |
| Normal | Useful progress and results. Successful non-interactive validation may be silent |
| `-q` | Show only warnings, errors and explicit data from cdh |
| `-v` / `-vv` | Add operational / debug detail |

Choose either quiet or verbose mode. Quiet mode still shows BuildKit and child-process output.

- **stdout** — Results and BuildKit output
- **stderr** — cdh progress and diagnostics

Redirected output is plain text.

## Local files

- Use real paths for sources and parent directories. cdh rejects symlinks, junctions and special files.
- On macOS, use `/private/tmp` and `/private/var` to avoid symlink aliases.
- Prevent untrusted processes from changing inputs while cdh reads them.

### Choose a copy method

The default `[cdh].local_file_mode = "auto"` suits most builds. It applies to local files, directory contents and local custom nodes.

| Mode | When to use it | If fast cloning is unavailable |
| --- | --- | --- |
| `auto` (default) | Try a fast copy-on-write clone | Use ordinary copying |
| `clone` | Require a copy-on-write clone | Fail without publishing the build context |
| `copy` | Always copy the file contents | No clone is attempted |

Prepared files are independent of their sources. Clones can save local disk space, but Docker still reads the data and sends it to remote builders.

- On macOS, clones retain extended attributes.
- In `auto` mode, cross-volume copies and immutable or append-only sources use ordinary copies.
- Permission, storage and I/O errors stop preparation.

### Content checks

| Choice | Reads and checks |
| --- | --- |
| `content_lock = false` (default) | Check structure only during planning. Copying, comparison and Docker can still read the bytes |
| `content_lock = true` | Reads and hashes selected content, verifies it during preparation, and verifies build-file content in the final image |
| `--check` | Streams source/context bytes for comparison, including unlocked files |

Hashing and comparison read whole files in chunks. A dry run or a fast clone may succeed before an unlocked file reveals a read error during copying, comparison or Docker use.

For [local nodes](configuration.md#use-git-or-local-source), the digest covers the selected source and root `.dockerignore` before installation. Scripts can change the installed files.

## Include hooks

Pass the same directory to validate, render and build when your configuration references build hooks.

```bash
cdh host validate -f cdh.toml --build-hooks-dir build-hooks
cdh host build -f cdh.toml -t my-comfy:dev --load --build-hooks-dir build-hooks
```

For [runtime hooks](runtime.md#runtime-hooks-and-startup-readiness), add `--runtime-hooks-dir runtime-hooks` only to `render` and `build`. Keep the same ordered `-f` files throughout.

## Package sources

| Package | Source |
| --- | --- |
| Ordinary packages and generic transitive dependencies | `[python].index_url` |
| PyTorch group packages installed from an index | CUDA-specific PyTorch index only |
| Supported direct references | The specified source, except for protected foundation packages |

For direct sources, cdh checks the installed package name and version. See [lock limits](#what-a-lock-does-and-does-not-preserve) when you need to reproduce a build.

Choose a base image with the compilers, headers and libraries your packages need. Making compiler settings available does not install missing development tools.

- Package builds inherit supported proxy and toolchain settings from the base image and `[system.env]`.
- Configure sources in the Python and PyTorch fields. cdh manages interpreter paths and constraints.
- Check that commands from different tools have unique names.
