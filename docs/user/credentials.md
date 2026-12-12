# Build with private sources

English | [简体中文](credentials.zh-CN.md)

Keep credentials outside `cdh.toml`. Choose a build method below based on the source.

For access after startup, see [runtime downloads](downloads.md#rotate-a-runtime-token).

| Source | Method | Who gets access during the build |
| --- | --- | --- |
| Git over HTTPS | [Username and token](#git-over-https) | Host Git and the combined node installation step |
| Git over SSH | [Forward the default agent](#git-over-ssh) | Node installation step |
| HTTP file | [HTTPX Bearer token](#private-models) | File download step |

> [!WARNING]
> **Trust every installer and hook in the node installation step.**
>
> - With any direct Git node, the whole step can access every token referenced by active Git rules, including those for submodules.
> - Scripts can use a forwarded agent or copy credentials to files and output.

Use short-lived, read-only credentials limited to the repositories you need.

## Git over HTTPS

Save the following as `private.toml` next to `cdh.toml`. Update both URLs and use the username required by your provider.

```toml
[secrets.github_pat]
env = "CDH_GITHUB_PAT"

[[cdh.git.credentials]]
match = "https://github.com/example-private/"
username = "x-access-token"
password = { secret = "github_pat" }

[[comfyui.custom_nodes]]
type = "git"
url = "https://github.com/example-private/private-node.git"
```

Set `CDH_GITHUB_PAT` on the host, then build with both files.

```bash
cdh host build -f cdh.toml -f private.toml -t my-comfy:dev --load
```

### Choose one secret source

| Source | Setting |
| --- | --- |
| Host environment | `env = "CDH_GITHUB_PAT"` |
| Local file | `file = "secrets/github-pat"` |

- Set exactly one of `env` or `file`. Values can contain up to 65,525 bytes.
- Use a regular file without a trailing newline or symlinks. Restrict access with file permissions or a Windows ACL.
- Git passwords must be nonempty and free of NUL, carriage returns and newlines.

### Limit where Git uses a credential

- Match the scheme, host, port and a path-segment prefix. The longest matching path wins.
- Prefer HTTPS. HTTP exposes credentials in transit and triggers a warning.
- Check Git's own URL rewrites and redirects as well.

## Git over SSH

1. Load the key into the default SSH agent.
2. Add the server host key to a default known-hosts file.
3. Use an explicit host and port matching that entry, e.g. `ssh://git@example.test:2222/group/node.git`.
4. Build with `--ssh`.

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load --ssh
```

| Host | Agent and trust files |
| --- | --- |
| POSIX | Requires `SSH_AUTH_SOCK`. cdh forwards the default agent and existing default user/system known-hosts files |
| Windows | Docker/BuildKit selects the default agent. cdh supplies existing user `~/.ssh/known_hosts` and `known_hosts2`, not system trust files |

- cdh leaves key loading and trust setup to you. It does not copy `~/.ssh/config`.
- SSH aliases, `ProxyJump`, custom key or trust-file selectors and raw private key files are unsupported.
- Configure HTTPS credentials separately.

With no direct Git nodes, cdh warns and skips forwarding. Check Git and OpenSSH diagnostics for host key, submodule or authentication failures.

## Private models

Set `HF_TOKEN` on the host. Supply the token alone, without a `Bearer ` prefix, whitespace or trailing newline.

Add the following to your build configuration. Replace both the model URL and the matching prefix.

```toml
[secrets.hf_read]
env = "HF_TOKEN"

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

### When does cdh read tokens?

- Validation and rendering check download references without reading token values.
- If any file uses HTTPX, `host build` reads all tokens referenced by active download rules.
- To fetch the model again after startup, supply [runtime credentials](downloads.md#rotate-a-runtime-token) separately.

### What happens on redirects?

HTTPX checks the destination on every request, ignoring the query string. An HTTPS rule only authorizes HTTPS.

| Destination | HTTPX behavior |
| --- | --- |
| Same rule | Keep the token |
| Different rule | Use the new rule's token |
| No matching rule | Remove the cdh token |

aria2 cannot enforce these rules. cdh rejects aria2 for a protected starting URL.

If a public aria2 download redirects to a protected URL, it receives no cdh token.

## Check a rotated credential

BuildKit can reuse a cached step after a token or SSH key changes. To verify access, force the step to run again, for example with `--no-cache` in a [manual Buildx build](build-and-lock.md#build-a-prepared-directory).
