# Build with private sources

English | [简体中文](credentials.zh-CN.md)

Keep credentials outside `cdh.toml`. Choose the method by what needs access. For a token used after startup, follow [runtime downloads](downloads.md#rotate-a-runtime-token).

| Source | Method | Who gets access during the build |
| --- | --- | --- |
| Git over HTTPS | [Username and token](#git-over-https) | Host Git and the combined node installation step |
| Git over SSH | [Forward the default agent](#git-over-ssh) | Node installation step |
| HTTP file | [HTTPX Bearer token](#private-models) | File download step |

**Trust every node installer and hook in the step.** When any direct Git node is present, the combined step gets every token referenced by the active Git rules, even for submodules. Scripts can use a forwarded agent or copy secrets into files and output. Use short-lived, read-only credentials limited to the required repositories.

## Git over HTTPS

Save this as `private.toml` next to `cdh.toml`. Replace the example organization and repository in both URLs. Set `CDH_GITHUB_PAT` in the host environment before building.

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

```bash
cdh host build -f cdh.toml -f private.toml -t my-comfy:dev --load
```

A source selects exactly one `env` or `file`. A file source can be written as `file = "secrets/github-pat"`. Create a regular file without a trailing newline and restrict its permissions or Windows ACL. Host secret files cannot be symlinks. Values are limited to 65,525 bytes. Git passwords must be non-empty and contain no NUL, carriage return or newline.

Routes match scheme, host, port and a path-segment prefix. The longest matching path wins. Prefer HTTPS. HTTP exposes credentials in transit and triggers a warning. Git applies its own URL rewrites and redirects. Check those settings when restricting credential use. Consult the credential provider for the required username.

## Git over SSH

Load the key into the default SSH agent and add the server host key to a default known-hosts file. Include `--ssh` when you build.

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load --ssh
```

| Host | Agent and trust files |
| --- | --- |
| POSIX | Requires `SSH_AUTH_SOCK`. cdh forwards the default agent and existing default user/system known-hosts files |
| Windows | Docker/BuildKit selects the default agent. cdh supplies existing user `~/.ssh/known_hosts` and `known_hosts2`, not system trust files |

cdh does not load keys, add host keys or copy `~/.ssh/config`. Use explicit hosts and ports, such as `ssh://git@example.test:2222/group/node.git`, with matching known-hosts entries. SSH aliases, `ProxyJump`, custom key/trust-file selectors and raw key files are not supported. HTTPS credentials are configured separately.

With no direct Git nodes, cdh warns and skips forwarding. Check Git and OpenSSH diagnostics for host key, submodule or authentication failures.

## Private models

Add this to a build configuration layer. Replace the model URL and path prefix with your own and set `HF_TOKEN` on the host.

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

Supply the bare Bearer token without a `Bearer ` prefix, whitespace or trailing newline. HTTPX selects a route for each request, including redirects. Leaving all routes removes the cdh token. Entering another uses its token. Query strings do not select routes. An HTTPS route does not authorize an HTTP destination.

aria2 cannot enforce this credential scope. An initially protected URL using aria2 is rejected. A public aria2 request that later redirects to a protected endpoint receives no cdh token.

When any file uses HTTPX, `host build` reads all tokens referenced by active download rules. Validation and rendering check those references without reading download tokens. Provide [separate runtime credentials](downloads.md#rotate-a-runtime-token) if the container must fetch the model again.

## Check a rotated credential

BuildKit can reuse a cached step after a token or SSH key changes. To verify access, force the step to run again, for example with `--no-cache` in a [manual Buildx build](build-and-lock.md#build-a-prepared-directory).
