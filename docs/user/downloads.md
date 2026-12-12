# Download models

English | [简体中文](downloads.zh-CN.md)

Decide when the file should arrive. Use [mounted storage](runtime.md#keep-models-and-download-state) to keep downloads when replacing a container.

| Goal | Put `[[files]]` in | Effect |
| --- | --- | --- |
| Include the model in the image | `cdh.toml` | A failed download fails the build. HTTP entries also become runtime defaults |
| Fetch on the GPU host | [Mounted config](runtime.md#mount-configuration) | The container checks the target on startup and application restart |

Replace the example URL and filename. The target is relative to the ComfyUI directory.

For a private model, use HTTPX and supply [build credentials](credentials.md#private-models) or a [runtime token](#rotate-a-runtime-token).

```toml
[[files]]
type = "http"
source = "https://models.example.org/model.safetensors"
target = "models/checkpoints/model.safetensors"
download_mode = "sync"
```

At runtime, use HTTP files only. cdh compares [normalized target paths](configuration.md#add-models-and-workflows) when merging entries.

- To change an entry, specify the same target and the fields to update.
- To append a file, choose a new target.
- To clear the list, put `files = []` at the top of the configuration file.

## Handle startup failures

**If startup requires the model**, choose `sync` and `fail`.

Set the retry and failure options under `[cdh]`.

- `download_max_attempts` counts the first attempt.
- `download_failure_policy` defaults to `"continue"`. The table shows what happens after ordinary download errors exhaust the attempts.

| `download_mode` | `continue` | `fail` |
| --- | --- | --- |
| `sync` (before pre-start hooks) | Move to the next file | Abort startup |
| `async` (queued before ComfyUI starts) | Move to the next file | Stop the queue and leave ComfyUI running |

Unsafe paths, permissions or file state always stop the operation. So do failures to save data or recovery state.

## Replace an existing file

For content verification, set `checksum = "sha256:…"` using 64 hexadecimal digits from a trusted source. Without this value, cdh cannot verify the expected digest.

- **At build time**, cdh reuses files with a matching checksum and downloads replacements otherwise.
- **At runtime**, you can also set `overwrite`. The default is `false`.

| Existing target | `overwrite` | Result |
| --- | --- | --- |
| Matches checksum | Either | Keep verified file |
| Differs from checksum | `false` | Keep existing file and fail |
| Differs from checksum | `true` | Replace after new content verifies |
| No checksum supplied | `false` | Keep the existing regular file |
| No checksum supplied | `true` | Replace after the download completes |

The old file stays in place until its replacement is ready. If a later operation fails, check which file is present before retrying.

## Rotate a runtime token

The container needs its own credentials. Add the source, route and file to your mounted `config.toml`.

```toml
[secrets.hf_read]
file = "/run/secrets/hf_read"

[[cdh.downloader.credentials]]
match = "https://huggingface.co/acme/private-model/"
type = "bearer"
token = { secret = "hf_read" }

[[files]]
type = "http"
source = "https://huggingface.co/acme/private-model/resolve/main/model.safetensors"
target = "models/checkpoints/model.safetensors"
downloader = "httpx"
```

Mount the token **directory** read-only at `/run/secrets` so the container sees file replacements. See [token format and matching](credentials.md#private-models).

- Deployment-managed links such as Kubernetes Secret projections must resolve to regular files.
- cdh excludes tokens from state and logs. Limit access by other code running as the same user.

### Replace a file-backed token

1. Replace the mounted source value.
2. Run `docker exec comfyui cdh container runtime restart`.
3. Check logs for pending downloads that need the new value.

cdh reads the token on the first protected request and reuses it until the application restarts. Changing the token alone leaves completed downloads untouched.

If you supply the token through an **environment variable**, recreate the container to change it.

### Diagnose token failures

| Symptom | What happens |
| --- | --- |
| Missing, unreadable or malformed token | Local credential check fails without retrying |
| HTTP 401 or 403 | Normal download retries and the [failure policy](#handle-startup-failures) apply |
