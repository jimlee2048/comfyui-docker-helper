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

Reuse both volumes on replacement. Mount other [download destinations](downloads.md) separately. Stop the old container first. Only one container can write to these targets and state at a time. Let cdh manage `state.json`.

## Mount configuration

Create `runtime/config.toml` on the Docker host. For example, give ComfyUI up to 20 seconds to shut down.

```toml
[cdh]
shutdown_timeout = 20
```

Use a free container name and port. If you already ran the quick start, preserve your data before stopping and removing the old container. This POSIX shell example mounts the **directory** so cdh can see a replacement file. In other shells, supply the absolute host path.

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

Later sources override earlier ones. Unknown fields or invalid settings prevent startup. Known build-only fields produce a warning and are ignored.

```text
Built-in defaults → Image defaults → Mounted config.toml → Container environment
```

## Apply a change

| Change | How to apply it |
| --- | --- |
| Mounted ComfyUI, download, SSH settings or hooks | `cdh container runtime restart` inside the running container |
| A file-backed download token | Replace the file and restart the application. Pending requests read the new value |
| Valid log recording settings | Restart the whole container. Application restart retains the current recording settings |
| Container environment, port publication or mounts | Recreate the container with the new Docker options |
| Installed packages, ComfyUI version, baked files or hooks | Rebuild the image, then recreate the container |

Use `docker restart comfyui` to restart the container. To reload application settings without replacing the container, run these commands as its default user.

```bash
docker exec comfyui cdh container runtime restart
docker exec comfyui cdh container runtime status
docker exec comfyui cdh container runtime status --json
```

The application restarts with the original container environment. Passing variables to `docker exec` changes only the client. Keep `/opt/uv/bin` on `PATH`. Use a workflow to verify model and GPU operation.

| Situation | Outcome |
| --- | --- |
| Normal restart | Wait for the process to start. With post-start hooks, also wait for readiness and hook completion |
| Asynchronous downloads | Restart can finish while transfers are still running |
| Another restart is running | Request fails busy |
| `Ctrl-C` before acceptance | Cancels the request |
| `Ctrl-C` after acceptance | Ends the local wait. The operation continues. Check `status` |
| Restart fails | Reports failure, cleans up and exits the container nonzero |

## Environment overrides

Mounted tables inherit omitted fields. Ordinary lists replace the earlier list. `[]` clears it. Files merge by target, credentials replace by matching route, and named secret sources replace as complete definitions. After merging, `SSH_PUB_KEY` appends one key unless it is already present.

Use structured `comfyui.listen` and `comfyui.port`, or `CDH_COMFYUI_LISTEN` and `CDH_COMFYUI_PORT`, for those settings. Do not put `--listen`, `--port`, `--auto-launch` or `--disable-auto-launch` in `extra_args`. `CDH_COMFYUI_EXTRA_ARGS` uses shell-style word parsing without running a shell. `TZ` overrides the image timezone for programs that honor it. Use the following variables for other startup settings.

| Setting | Environment variable |
| --- | --- |
| Default downloader and mode | `CDH_DEFAULT_DOWNLOADER`, `CDH_DEFAULT_DOWNLOAD_MODE` |
| Attempt limit and failure policy | `CDH_DOWNLOAD_MAX_ATTEMPTS`, `CDH_DOWNLOAD_FAILURE_POLICY` |
| Shutdown budget | `CDH_SHUTDOWN_TIMEOUT` |
| SSH access | `SSH_ENABLE`, `SSH_PORT`, `SSH_PASSWORD`, `SSH_PUB_KEY` |

The [full example](../../examples/full.toml) documents setting values and the `CDH_LOG_*` recording overrides.

## Read logs

To see early startup failures, use `docker logs comfyui`. While the container is running, use cdh to read retained output from ComfyUI, hooks and services. **Review logs before sharing.** Child output can contain secrets.

```bash
docker exec comfyui cdh container runtime logs --tail 200
docker exec comfyui cdh container runtime logs --tail 200 --follow
docker exec comfyui cdh container runtime logs --tail 0 --follow
docker exec comfyui cdh container runtime logs > runtime.log
```

Without a tail limit, queries return all retained history. `--tail all` does the same. `-n` and `-f` are short forms. `--tail 0 --follow` watches only new output. Following survives application restart, but reconnect after a container restart. `Ctrl-C` ends only the client and returns 130.

The client combines captured stdout and stderr on stdout and sends diagnostics to stderr. Separate exec and SSH sessions are outside this history.

Select the recording mode under `[cdh.logs]` in the image or mounted TOML.

| Mode | Available history |
| --- | --- |
| `file` (default) | Rotating files and recent memory output, without duplicated bytes |
| `memory` | Recent output retained in memory. Old files are not read |
| `none` | No new history. Existing cdh log files can still be read with a warning |

Live-only viewing works in every mode, and recording choices do not disable Docker output. In `none`, history followed by live output warns about the unrecorded interval. With no stored files the query succeeds with an empty result.

The [log settings](../../examples/full.toml) limit memory and individual files separately. Defaults retain up to 20 MiB of memory payload and 100 MiB of file payload, plus overhead.

### Persist log files

Memory survives application restart, not container restart. Written files survive restarting the same container. Use a volume or bind mount to retain them when replacing it. tmpfs does not persist.

Mount a parent directory and let cdh create a private child. Add these options to `docker run`.

```text
--mount type=volume,source=cdh-logs,target=/logs
--env CDH_LOG_DIRECTORY=/logs/cdh
```

- A typical `0755` volume root works as a parent. Use real, safely owned directories without links. The runtime user must own the private child (`0700`) and its files (`0600`). cdh leaves existing mount permissions alone.
- Stop the old container before reusing the directory. Give each concurrent replica a separate directory. Leave active files and rotation markers under cdh control.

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

**SSH grants root access.** Sessions inherit the container environment, including credentials. OpenSSH provides `TERM` and `SSH_AUTH_SOCK` for each connection. Enable SSH only for people you trust with those values.

1. Set `SSH_ENABLE=true` and supply `SSH_PUB_KEY` or `SSH_PASSWORD` at startup. SSH defaults to off.
2. For a key, copy one plain OpenSSH `.pub` line without options or a certificate. FIDO Ed25519 and ECDSA P-256 keys are supported.
3. Publish the SSH port with Docker if needed. The container generates its host keys.

| Condition | Outcome |
| --- | --- |
| Enabled without a valid credential | Warn and continue without SSH |
| Enabled with credentials, but setup fails | Fail container startup |
| sshd exits after ComfyUI starts | Issue a warning and keep ComfyUI running |

A login shell that reads the system profile enters `WORKSPACE`, falling back to `/root` with a warning if unavailable. A plain remote command such as `ssh root@host pwd` does not read that profile and starts in `/root`.

Prefer runtime configuration for public keys. Mount the entire `.ssh` directory if needed. A direct `authorized_keys` mount can prevent atomic replacement. Existing root-owned entries must not be group/world writable. Unsafe links, ownership, read-only mounts or other write failures stop startup. cdh creates `.ssh` with `0700` and writes keys with `0600`. Safe existing looser modes warn.

## Runtime hooks and startup readiness

Bake hooks with `--runtime-hooks-dir`, or mount deployment scripts under `/etc/cdh/runtime/hooks`. Each source has `pre-start.d`, `post-start.d` and `stop.d`. Only direct regular `.sh` and `.py` files run. Other ordinary entries are ignored with warnings, while unsafe entries or read failures stop startup.

Baked hooks run before mounted hooks, in lexical filename order within each phase. Shell scripts use Bash and Python scripts use the application interpreter, with `COMFYUI_PATH` as their working directory. Both are trusted code. Mounted hooks are outside the image lock. See [examples](../../examples/runtime-hooks/).

Startup and accepted restarts follow the same sequence.

1. Finish synchronous downloads.
2. Run pre-start hooks and start optional SSH.
3. Accept the asynchronous download queue and start ComfyUI.
4. If post-start hooks exist, wait for readiness and run them.

With post-start hooks, cdh waits for ComfyUI's API to respond before running them. Process exit or timeout fails startup. Without those hooks, it starts ComfyUI without waiting for the API.

If a hook starts a background service and exits, cdh no longer supervises that service. Pair it with a stop hook that requests shutdown through the service's own interface or a validated process identity and waits for exit. This gives the service time to finish its work before the container exits.

## Signals and shutdown

Docker's stop signal reaches cdh through Tini. On the first `SIGTERM` or `SIGINT`, cdh cancels downloads and SSH, runs stop hooks while ComfyUI is available, signals ComfyUI, and waits for its managed processes to exit.

| Setting or event | Effect |
| --- | --- |
| `shutdown_timeout` (default 8 seconds) | Total shutdown/restart budget, with the final two seconds reserved for signaling ComfyUI and reaping managed children |
| Hook time expires | Terminate the current hook and skip later hooks |
| Total time expires, or a second signal arrives | Force shutdown. Force-killed ComfyUI normally yields exit code 137 |
| Docker stop during application restart | Stop the container without starting another ComfyUI process |
| Natural ComfyUI exit | Keep the exit status and clean up services without running stop hooks |
| `shutdown_timeout = -1` | Disable cdh's outer/hook deadlines, not component bounds or Docker's deadline |

Set Docker's `--stop-timeout` or Compose's `stop_grace_period` longer than the cdh budget. For example, allow Docker 30 seconds when cdh has 20. The external hard limit is independent. No cleanup can continue after `SIGKILL`.
