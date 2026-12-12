# Build and lock images

English | [简体中文](build-and-lock.zh-CN.md)

For a [first build](../../README.md#quick-start), run `cdh host build` directly. It prepares a directory of Docker inputs (the **build context**) and calls Buildx. Use `render` separately when you want to inspect, compare or move that directory.

```text
cdh.toml → cdh host build → .cdh/build/current/ → Buildx → my-comfy:dev
                             ├─ config.lock.toml
                             └─ Dockerfile
```

The default context is relative to the working directory. Its `config.lock.toml` records resolved inputs for later builds. Keep the whole directory to reuse it with `--locked`. Choose a separate `--context-dir` for each independent configuration.

## Reuse or update a lock

Use `host build` to create the image or `host render` to prepare the context alone. Only `render` accepts `--check` and `--dry-run`.

| Need | Mode | Result |
| --- | --- | --- |
| Build after editing configuration | Default | Reuse unchanged inputs and update the context and lock for additions, changes and removals |
| Require an already prepared matching context | `--locked` | Fail on mismatch. Leave the context and lock untouched |
| Refresh moving selections | `--upgrade-lock` | Resolve moving selections again, retain unchanged exact selections, write the updated lock/context |
| Check whether a context matches | `--check` | Compare structure and local bytes without publishing changes |
| Preview preparation | `--dry-run` | Show the plan and output choices without publishing changes |

For example, after a normal build, check the default context and rebuild from the same locked inputs.

```bash
cdh host render -f cdh.toml -o .cdh/build/current --check
cdh host build -f cdh.toml -t my-comfy:dev --load --locked
```

- `--check` compares local bytes even for unlocked files. `--locked` checks their structure and only verifies content you chose to lock.
- Checks and previews can contact providers and use Docker to resolve missing inputs. `--locked` keeps resolution offline. Buildx can still download packages.
- Use at most one of `--locked` and `--upgrade-lock`. Either can accompany `--dry-run`. Use `--check` on its own. If cdh reports an invalid lock, remove that lock and regenerate it.

### What a lock does and does not preserve

The lock records selected direct inputs, such as resolved versions, Git commits and opted-in local content. Moving package URLs are refreshed by `--upgrade-lock` even if the URL text contains a version or commit. Locking a direct package URL records its request and resolved top-level version, not its artifact bytes or an observed VCS commit.

Transitive dependencies, hooks, installers and deployment changes can produce different results with the same lock. The final `/opt/cdh/build/manifest.json` records the checks performed after construction.

## Publish an image

Sign in to your registry and replace the example destination. Use `--push` for the registry or `--load` for local Docker.

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push
```

A `-t` list replaces `[build].tags` as a whole. Use these expressions in the tag portion of the image name.

| Expression | Value |
| --- | --- |
| `${{ comfyui.release }}` | Release without `v`. Requires a release selection |
| `${{ comfyui.commit }}` | Full commit |
| `${{ comfyui.commit.prefix(n) }}` | First 12–40 commit characters |

An image name without a tag means `latest`. Resolved targets must be unique. Changing tags or load/push selection does not change image content or invalidate the prepared context. Multi-tag push is not transactional: inspect registry state after a partial failure.

### Share a build cache

Use `--cache-from` to read a cache and `--cache-to` to write one.

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push \
  --cache-from "type=registry,ref=registry.example.com/cache/my-comfy:build" \
  --cache-to "type=registry,ref=registry.example.com/cache/my-comfy:build,mode=max"
```

Either option can be used independently. Authenticate through Docker or the cache backend, not credentials embedded in option values. Docker owns cache backend compatibility.

## Build a prepared directory

If you still have the directory from `host build`, skip the render command and copy that directory directly.

Use `render` on the source machine. Copy the **entire directory**, including hidden files, to the builder. Protect access to that directory and the cache. They can contain local files and scripts.

```bash
cdh host render -f cdh.toml -o .cdh/build/current
```

`--overwrite` replaces only a valid cdh-owned context. cdh prepares a complete replacement first, but interruption during replacement can leave the output absent and the old context in a sibling backup. If an error reports a retained backup, preserve it for recovery before retrying.

For public inputs, run this on the builder from the parent of `.cdh`. To read changed local sources, render again before copying.

```bash
docker buildx build --load -t my-comfy:dev .cdh/build/current
```

For private inputs, prefer [cdh credential handling](credentials.md). When calling Buildx yourself, supply and clean up the mounts in the generated Dockerfile. This example supplies the `github_pat` secret from the environment.

```bash
docker buildx build \
  --secret "type=env,id=cdh-git-credential-github_pat,env=CDH_GITHUB_PAT" \
  --load -t my-comfy:dev .cdh/build/current
```

Downloader routes use file-backed mounts named `cdh-downloader-credential-<name>`. Never pass tokens as build arguments or place them in the context. For SSH, add `--ssh default` and the required trust-file secret, for example `--secret "type=file,id=cdh-ssh-known-hosts-user,src=$HOME/.ssh/known_hosts"` in a POSIX shell. The Dockerfile lists other supported IDs. Omit trust-file mounts whose source does not exist. SSH and HTTPS inputs can coexist.

## Build hosts

- Docker Engine runs Linux `amd64` containers to resolve inputs. On ARM, use emulation or an amd64 endpoint. Selecting a remote Buildx builder alone does not change the Engine.
- Buildx builds Linux `amd64` images. On Windows use Docker Desktop in Linux container mode or an equivalent endpoint. Install Git for Windows for Git-backed inputs.

### Output detail and streams

Put detail options before `host`, for example `cdh -v host validate -f cdh.toml`.

| Option | Effect |
| --- | --- |
| Normal | Useful progress and results. Successful non-interactive validation may be silent |
| `-q` | Show only warnings, errors and explicit data from cdh |
| `-v` / `-vv` | Add operational / debug detail |

Quiet and verbose cannot be combined. Results and BuildKit output use stdout. cdh progress and diagnostics use stderr. Redirected output is plain text. Quiet does not suppress BuildKit's output or child-process output.

## Local files

Use real paths for local sources and their parent directories. cdh rejects symlinks, junctions and special files. On macOS, use `/private/tmp` and `/private/var` rather than their usual symlink aliases. Do not let untrusted processes modify selected inputs while cdh reads them.

Keep `[cdh].local_file_mode = "auto"` unless you need a specific copying method. This setting applies to local files, directory contents and local custom nodes.

| Mode | When to use it | If fast cloning is unavailable |
| --- | --- | --- |
| `auto` (default) | Try a fast copy-on-write clone | Use ordinary copying |
| `clone` | Require a copy-on-write clone | Fail without publishing the build context |
| `copy` | Always copy the file contents | No clone is attempted |

Prepared files are independent of their sources. Cloning can save disk space. Docker still reads the files and remote builders receive the data. On macOS, clones retain extended attributes. Cross-volume copies and immutable or append-only sources use ordinary copies in `auto` mode. Permission, storage and I/O errors stop preparation.

### Content checks

| Choice | Reads and checks |
| --- | --- |
| `content_lock = false` (default) | Check structure only during planning. Copying, comparison and Docker can still read the bytes |
| `content_lock = true` | Reads and hashes selected content, verifies it during preparation, and verifies build-file content in the final image |
| `--check` | Streams source/context bytes for comparison, including unlocked files |

Hashing and comparison read complete files in chunks. With unlocked inputs, read errors may first appear during copying, comparison or Docker use. Dry-run and fast cloning can finish before those reads occur.

For local nodes, the digest covers the selected source and root `.dockerignore` before installation. Scripts can change the installed files. See [local nodes](configuration.md#use-git-or-local-source).

## Include hooks

Pass the same directory to validate, render and build when your configuration references build hooks.

```bash
cdh host validate -f cdh.toml --build-hooks-dir build-hooks
cdh host build -f cdh.toml -t my-comfy:dev --load --build-hooks-dir build-hooks
```

For [runtime hooks](runtime.md#runtime-hooks-and-startup-readiness), add `--runtime-hooks-dir runtime-hooks` only to `render` and `build`. Keep the same ordered `-f` files throughout.

## Package sources

Ordinary packages and generic transitive dependencies use `[python].index_url`. Index-backed PyTorch-group packages use the CUDA-derived PyTorch index without fallback to the ordinary index. Supported non-protected direct references retain their authored source. Protected foundation packages cannot be replaced that way.

For direct sources, cdh checks the installed package name and version. See [lock limits](#what-a-lock-does-and-does-not-preserve) when you need to reproduce a build.

Choose a base image with the compilers, headers and libraries your packages need. Making compiler settings available does not install missing development tools.

Package builds use supported proxy and toolchain values from the base image and `[system.env]`. Use the dedicated Python and PyTorch fields for package sources. cdh controls interpreter paths and constraints. Commands from separate tools must have unique names.
