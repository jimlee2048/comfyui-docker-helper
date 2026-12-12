# Download models

English | [简体中文](downloads.zh-CN.md)

Decide when the file should arrive. Use [mounted storage](runtime.md#keep-models-and-download-state) to keep downloads when replacing a container.

| Goal | Put `[[files]]` in | Effect |
| --- | --- | --- |
| Include the model in the image | `cdh.toml` | A failed download fails the build. HTTP entries also become runtime defaults |
| Fetch on the GPU host | [Mounted config](runtime.md#mount-configuration) | The container checks the target on startup and application restart |

Replace the example URL and filename. The destination is relative to the ComfyUI directory. For authenticated downloads use HTTPX with [build credentials](credentials.md#private-models) or a [runtime token](#rotate-a-runtime-token).

```toml
[[files]]
type = "http"
source = "https://models.example.org/model.safetensors"
target = "models/checkpoints/model.safetensors"
download_mode = "sync"
```

Only HTTP files are supported at runtime. Entries with the same normalized target update earlier fields. New targets append. Use `files = []` at the top of the file to clear the list. Follow the [destination rules](configuration.md#add-models-and-workflows).

## Handle startup failures

Runtime defaults to `download_failure_policy = "continue"`. Set it under `[cdh]`. `download_max_attempts` includes the first attempt. After ordinary download errors exhaust the attempts, the mode determines what happens.

| `download_mode` | `continue` | `fail` |
| --- | --- | --- |
| `sync` (before pre-start hooks) | Move to the next file | Abort startup |
| `async` (queued before ComfyUI starts) | Move to the next file | Stop the queue and leave ComfyUI running |

For a required model, choose `sync` and `fail`. Unsafe paths, permissions or file state and failures to save data or recovery state always stop the operation.

## Replace an existing file

Supply `checksum = "sha256:…"` with 64 hex digits from a trusted source. Only runtime entries accept `overwrite` (default `false`). At build time, a matching checksum lets cdh reuse the file. Otherwise it downloads a replacement.

| Existing target | `overwrite` | Result |
| --- | --- | --- |
| Matches checksum | Either | Keep verified file |
| Differs from checksum | `false` | Keep existing file and fail |
| Differs from checksum | `true` | Replace after new content verifies |
| No checksum supplied | `false` | Keep the existing regular file |
| No checksum supplied | `true` | Replace after the download completes |

The old file stays in place until the replacement is ready. If a later operation fails after replacement, the new file may already be present. Inspect it before retrying. Without a checksum, cdh cannot check the file against an expected content digest.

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

Mount the token directory read-only at `/run/secrets` so file replacements remain visible. Deployment-managed links such as Kubernetes Secret projections must resolve to regular files. Limit access by other code running under the same user. See [token format and matching](credentials.md#private-models).

1. Replace the mounted source value.
2. Run `docker exec comfyui cdh container runtime restart`.
3. Check logs for pending downloads that need the new value.

A value is read when first needed for a protected request and reused until application restart. Completed files that need no request need no token and are not redownloaded merely because it changed. Changing environment-backed values requires recreating the container.

Missing, unreadable or malformed tokens fail locally without retrying that credential error. HTTP 401/403 responses are ordinary download failures. Synchronous/asynchronous failure policy still applies. cdh excludes tokens from its state and logs. Other code running as the same user can still read secrets available to that user.
