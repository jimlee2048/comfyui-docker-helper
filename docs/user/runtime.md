# Operate a ComfyUI container

English | [简体中文](runtime.zh-CN.md)

For [first startup and GPU requirements](../../README.md#run-comfyui), start with the README. The commands below assume an image named `my-comfy:dev` and a container named `comfyui`.

| Task | Command |
| --- | --- |
| Check startup errors | `docker logs --tail 100 comfyui` |
| Check application status | `docker exec comfyui cdh container runtime status` |
| Stop the container | `docker stop comfyui` |
| Start the same container | `docker start comfyui` |

## Keep models and download state

**Before removing a container**, copy out anything you need from its writable layer, including your workflows and outputs. Adding volumes to a new container cannot recover data from a deleted one.

For new containers, mount both the model directory and cdh recovery state. With the default ComfyUI path, add these options before the image name in `docker run`.

```text
--mount type=volume,source=comfy-models,target=/workspace/ComfyUI/models
--mount type=volume,source=cdh-state,target=/var/lib/cdh/runtime
```

- Stop the old container before reusing both volumes. Only one container may write to these targets and the recovery state at a time.
- Mount other [download targets](downloads.md) separately.
- Leave `state.json` under cdh control.

## Mount configuration

Create `runtime/config.toml` on the Docker host. For example, give ComfyUI up to 20 seconds to shut down.

```toml
[cdh]
shutdown_timeout = 20
```

**Before running the example**, free the container name and port. If the quick-start container is running, save your data before stopping and removing it.

Mount the entire **directory** so cdh sees file replacements.

This example uses a POSIX shell. In other shells, enter the absolute host path directly.

```bash
docker run -d --name comfyui --gpus all \
  -p 127.0.0.1:8188:8188 \
  --mount "type=bind,source=$(pwd)/runtime,target=/etc/cdh/runtime,readonly" \
  --mount type=volume,source=comfy-models,target=/workspace/ComfyUI/models \
  --mount type=volume,source=cdh-state,target=/var/lib/cdh/runtime \
  --stop-timeout 30 \
  --env TZ=Asia/Shanghai \
  my-comfy:dev
```

### Which setting takes precedence?

For a given field, the first source that sets it wins.

1. Container environment variables
2. Mounted `config.toml`
3. Image defaults
4. Built-in cdh defaults

**Startup checks**

- Unknown fields or invalid settings prevent startup.
- cdh warns and ignores known build-only fields.

### How mounted configuration merges

| Input | Result |
| --- | --- |
| Table | Inherit omitted fields |
| Ordinary list | Replace the list or clear it with `[]` |
| Files | Merge by target path |
| Credential rules | Replace the whole rule for the same matching scope |
| Named secrets | Replace the whole definition by name |

## Apply a change

| Change | How to apply it |
| --- | --- |
| Mounted ComfyUI, download, SSH settings or hooks | `cdh container runtime restart` inside the running container |
| A file-backed download token | Replace the file and restart the application. Pending requests read the new value |
| Valid log recording settings | Restart the whole container. Application restart retains the current recording settings |
| Container environment, port publication or mounts | Recreate the container with the new Docker options |
| Installed packages, ComfyUI version, baked files or hooks | Rebuild the image, then recreate the container |

**Restart only the application** as the container's default user.

```bash
docker exec comfyui cdh container runtime restart
```

**Restart the entire container** to reload logging settings.

```bash
docker restart comfyui
```

**Check application status** after a restart.

```bash
docker exec comfyui cdh container runtime status
```

For scripts, request JSON output.

```bash
docker exec comfyui cdh container runtime status --json
```

Run a workflow to verify that the model and GPU work together.

### What to expect during an application restart

| Situation | Outcome |
| --- | --- |
| Normal restart | Wait for the process to start. With post-start hooks, also wait for readiness and hook completion |
| Asynchronous downloads | Restart can finish while transfers are still running |
| Another restart is running | Request fails busy |
| `Ctrl-C` before acceptance | Cancels the request |
| `Ctrl-C` after acceptance | Ends the local wait. Check `status` for the ongoing operation |
| Restart fails | Reports failure, cleans up and exits the container nonzero |

## Environment overrides

The application reuses the container's startup environment on restart. Variables passed to `docker exec` only affect the client.

| Setting | Environment variable |
| --- | --- |
| Listen address (`comfyui.listen`) | `CDH_COMFYUI_LISTEN` |
| Port (`comfyui.port`) | `CDH_COMFYUI_PORT` |
| Extra arguments | `CDH_COMFYUI_EXTRA_ARGS` |
| Default downloader | `CDH_DEFAULT_DOWNLOADER` |
| Default download mode | `CDH_DEFAULT_DOWNLOAD_MODE` |
| Attempt limit | `CDH_DOWNLOAD_MAX_ATTEMPTS` |
| Failure policy | `CDH_DOWNLOAD_FAILURE_POLICY` |
| Shutdown budget | `CDH_SHUTDOWN_TIMEOUT` |
| SSH service | `SSH_ENABLE`, `SSH_PORT` |
| SSH credentials | `SSH_PASSWORD`, `SSH_PUB_KEY` |
| Timezone for programs that honor it | `TZ` |

- Keep `/opt/uv/bin` on `PATH` if you override it.
- `SSH_PUB_KEY` appends one public key after merging, skipping duplicates.
- `CDH_COMFYUI_EXTRA_ARGS` splits words using shell syntax without executing a shell.
- Keep `--listen`, `--port`, `--auto-launch` and `--disable-auto-launch` out of `extra_args`.

The [full example](../../examples/full.toml) documents setting values and the `CDH_LOG_*` recording overrides.

## Read logs

**Review logs before sharing.** Child-process output can contain credentials.

For early startup failures, check Docker's logs.

```bash
docker logs comfyui
```

While the container is running, use cdh to read output from ComfyUI, hooks and services.

**Read the last 200 lines**

```bash
docker exec comfyui cdh container runtime logs --tail 200
```

**Read the last 200 lines and keep watching**

```bash
docker exec comfyui cdh container runtime logs --tail 200 --follow
```

**Watch only new output**

```bash
docker exec comfyui cdh container runtime logs --tail 0 --follow
```

**Save all retained history**

```bash
docker exec comfyui cdh container runtime logs > runtime.log
```

- `-n` is short for `--tail`. Omitting it returns all retained history, just like `--tail all`.
- `-f` (`--follow`) survives application restarts. Reconnect after a container restart.
- `Ctrl-C` ends only the client and returns 130.

The client combines captured stdout and stderr on stdout and sends diagnostics to stderr. Separate exec and SSH sessions are outside this history.

### Choose what to record

Select the recording mode under `[cdh.logs]` in the image or mounted TOML.

| Mode | Available history |
| --- | --- |
| `file` (default) | Rotating files and recent memory output, without duplicated bytes |
| `memory` | Recent output retained in memory. Old files are not read |
| `none` | No new history. Existing cdh log files can still be read with a warning |

All modes support live output and keep Docker output enabled.

With `none`, a history query succeeds with an empty result if no files exist. When switching from history to live output, cdh warns about the unrecorded interval.

The [log settings](../../examples/full.toml) limit memory and individual files separately. Defaults retain up to 20 MiB of memory payload and 100 MiB of file payload, plus overhead.

### Persist log files

| What changes? | What survives? |
| --- | --- |
| Restart the application | Memory and recorded files |
| Restart the same container | Files on persistent storage, including the container's writable layer |
| Replace the container | Files on a reused volume or bind mount |

Files on tmpfs are temporary.

Mount a parent directory and let cdh create a private child. Add these options to `docker run`.

```text
--mount type=volume,source=cdh-logs,target=/logs
--env CDH_LOG_DIRECTORY=/logs/cdh
```

- Use a safely owned parent directory without links. A typical `0755` volume root works.
- The runtime user must own the private directory (`0700`) and its files (`0600`). cdh leaves existing mount permissions unchanged.
- Stop the old container before reusing its directory. Give concurrent replicas separate directories.
- Leave active files and rotation markers under cdh control.

### Handle recording and query failures

| Symptom | Action or limit |
| --- | --- |
| File recording fails | cdh warns and keeps new output in memory. Fix storage and restart the container to retry. Missed file output is not backfilled |
| Query reports a gap or read failure | Available output may still be returned, but the command fails. Incomplete history does not enter follow mode |
| Old output was removed by normal retention | Increase retention or use external logging if needed |
| Slow follower is disconnected | Reconnect to resume viewing. ComfyUI continues running |
| Early startup error | Check Docker logs. cdh recording may not yet exist |

A recent tail can succeed even when earlier output is missing. Forced shutdown or storage failures can lose the last messages.

## SSH access

**SSH grants root access and exposes credentials in the container environment.** Only grant access to people you trust.

OpenSSH supplies `TERM` and `SSH_AUTH_SOCK` for each connection.

1. Set `SSH_ENABLE=true` and supply `SSH_PUB_KEY` or `SSH_PASSWORD` at startup. SSH defaults to off.
2. For a key, copy one plain OpenSSH `.pub` line without options or a certificate. FIDO Ed25519 and ECDSA P-256 keys are supported.
3. Publish the SSH port with Docker if needed. The container generates its host keys.

| Condition | Outcome |
| --- | --- |
| Enabled without a valid credential | Warn and continue without SSH |
| Enabled with credentials, but setup fails | Fail container startup |
| sshd exits after ComfyUI starts | Issue a warning and keep ComfyUI running |

- **Login shell** — Reading the system profile opens `WORKSPACE`. If unavailable, the shell warns and falls back to `/root`.
- **Remote command** — A command like `ssh root@host pwd` skips the profile and starts in `/root`.

### Mount SSH keys safely

Prefer runtime configuration for public keys. If a mount is necessary, mount the whole `.ssh` directory so cdh can atomically replace `authorized_keys`.

- Existing entries must belong to root and deny writes by group and others.
- cdh creates `.ssh` with `0700` and writes keys with `0600`. Looser but safe existing modes trigger a warning.
- Unsafe links, incorrect ownership, read-only mounts and other write failures prevent startup.

## Runtime hooks and startup readiness

Run only [hooks](../../examples/runtime-hooks/) you trust. Choose where to put them based on when they change.

| Source | How to supply hooks |
| --- | --- |
| Image | Pass `--runtime-hooks-dir` at build time |
| Deployment | Mount `/etc/cdh/runtime/hooks` separately from the image lock |

Each source uses `pre-start.d`, `post-start.d` and `stop.d`.

Within a phase, image hooks run first, then mounted hooks, in lexical filename order per source.

- Put regular files directly in the phase directory. Bash runs `.sh` files and the application interpreter runs `.py` files.
- Both run in `COMFYUI_PATH`.
- Other ordinary entries trigger a warning and are skipped. Unsafe entries or read failures prevent startup.

### Startup order

Startup and accepted restarts follow the same sequence.

1. Finish synchronous downloads.
2. Run pre-start hooks and start optional SSH.
3. Accept the asynchronous download queue and start ComfyUI.
4. If post-start hooks exist, wait for the ComfyUI API to respond, then run them.

An exit or timeout while waiting fails startup. With no post-start hooks, cdh skips the readiness wait.

**Background services** outlive the hook that starts them. Once the hook exits, cdh no longer supervises the service.

Add a stop hook that requests shutdown through a service control interface or a verified process identity, then waits for the service to exit.

## Signals and shutdown

Tini forwards Docker's stop signal to cdh. On the first `SIGTERM` or `SIGINT`, cdh takes these steps.

1. Cancel downloads and stop SSH.
2. Run stop hooks while ComfyUI is still available.
3. Signal ComfyUI and wait for managed processes to exit.

| Setting or event | Effect |
| --- | --- |
| `shutdown_timeout` (default 8 seconds) | Total shutdown/restart budget, with the final two seconds reserved for signaling ComfyUI and reaping managed children |
| Hook time expires | Terminate the current hook and skip later hooks |
| Total time expires, or a second signal arrives | Force shutdown. Force-killed ComfyUI normally yields exit code 137 |
| Docker stop during application restart | Stop the container without starting another ComfyUI process |
| Natural ComfyUI exit | Keep the exit status and clean up services without running stop hooks |
| `shutdown_timeout = -1` | Disable cdh's outer/hook deadlines, not component bounds or Docker's deadline |

Set Docker `--stop-timeout` or Compose `stop_grace_period` above the total cdh timeout. The example allows 20 seconds for cdh and 30 seconds for Docker.

The external deadline applies independently. Cleanup stops immediately on `SIGKILL`.
