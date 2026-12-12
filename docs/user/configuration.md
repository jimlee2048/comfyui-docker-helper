# Customize an image

English | [简体中文](configuration.zh-CN.md)

Start with [minimal.toml](../../examples/minimal.toml) saved as `cdh.toml`. Put each change in a second file so you can try it without editing the base. For field defaults and more examples, see [full.toml](../../examples/full.toml).

## Add a custom node

Choose one source for each node. Only install nodes and scripts you trust. Installers run during the build and can read credentials available to their step.

| Source | Use it for | Required setting |
| --- | --- | --- |
| [Registry](https://registry.comfy.org/) | Published nodes | Enable Manager and give the node ID |
| Git | A branch, tag or commit | Repository URL, optionally a `ref` |
| Local directory | Your own source tree | `source` and a unique `target_dir` |

### Install from the Registry

The minimal example turns Manager off. Save this as `node.toml` next to `cdh.toml` to enable it and install a node.

```toml
[comfyui]
install_manager = true

[[comfyui.custom_nodes]]
type = "registry"
id = "comfyui-custom-scripts"
```

Pass the files in the same order to both commands. Validation checks the combined configuration locally. The build resolves and installs the node.

```bash
cdh host validate -f cdh.toml -f node.toml
cdh host build -f cdh.toml -f node.toml -t my-comfy:dev --load
```

Manager provides `cm-cli` for Registry installs. To enable Manager in the running application, add `--enable-manager` to `comfyui.extra_args`. The separate `install_cli` switch installs comfy-cli for your own use. Both switches default to true when omitted.

### Use Git or local source

Replace the contents of `node.toml` with **one** of these examples and repeat the two commands above. Neither source requires Manager or comfy-cli.

For Git, cdh locks the resolved commit and checks it out with recursive submodules. For access to private repositories, see [credentials](credentials.md).

```toml
[[comfyui.custom_nodes]]
type = "git"
url = "https://github.com/pythongosssss/ComfyUI-Custom-Scripts.git"
ref = "main"
```

For local development, place the node directory beside `cdh.toml`. This copies its selected contents into `custom_nodes/my-node`.

```toml
[[comfyui.custom_nodes]]
type = "local"
source = "my-node"
target_dir = "my-node"
content_lock = true
```

Only the root `.dockerignore` filters a local node. cdh uses Docker SDK matching, keeps the rule file and includes it in the content lock. Without rules, it copies the whole tree. Check for private or hidden files first. Git and local targets must be distinct direct children of `custom_nodes`.

## Add models and workflows

For models that change often, [mount storage at runtime](runtime.md#keep-models-and-download-state). To ship files with the image, save the following as `files.toml` and use `-f cdh.toml -f files.toml` when validating and building. Place `artifacts` beside the **first** configuration file.

```toml
[[files]]
type = "local"
source = "artifacts/model.safetensors"
target = "models/checkpoints/model.safetensors"

[[files]]
type = "local"
source = "artifacts/workflows"
target = "user/default/workflows"
```

- **File or HTTP URL** — Give the full destination filename relative to the ComfyUI directory. [HTTP downloads](downloads.md) also become runtime defaults. Local files enter the image only at build time.
- **Directory** — Its contents go directly under `target`, including hidden files and empty directories. `.` selects the ComfyUI root. File trees ignore `.dockerignore` rules. Unrelated image files stay in place. File/directory conflicts fail the build.

Use real paths without symlinks, junctions or special files. Keep sources outside the build output and avoid overlapping destinations. Use `/` between components. Avoid `..`, backslashes, trailing slashes, control characters and names equal to `.cdh-staging` or starting with `.wh.` in mapped paths.

Files apply after node installation. Overwriting a node file leaves its installed dependencies unchanged. Image files have mode `0644` and directories `0755`. See [copying and locking local files](build-and-lock.md#local-files).

## Choose versions and packages

Set CUDA, PyTorch and ComfyUI versions in `cdh.toml`. For ComfyUI, choose a release, version constraint, `latest`, `nightly` or full lowercase commit. The commit must descend from the supported v0.11.0 baseline. If you override Python, specify an exact supported stable patch.

| Add | Field | Where it goes |
| --- | --- | --- |
| OS packages | `system.extra_packages` | Image system packages |
| ComfyUI dependencies | `python.extra_packages` | Application environment at `/opt/venv` |
| CUDA-specific packages | `pytorch.extra_packages` | Application environment, resolved with torch |
| Standalone commands | `python.uv_tools` | Isolated environments under `/opt/uv/tools`, commands in `/opt/uv/bin` |

Use named Python requirements such as `numpy>=2,<3` or `name @ https://example.com/package.whl`. Extras and markers refer to the configured Linux `amd64` Python. Inactive entries are skipped. Use public HTTP(S) or Git over HTTP(S) for direct references. Local paths, bare URLs, SSH, editable installs, installer options and metadata markers such as `extra` are unsupported.

**Keep tokens out of package URLs and `[system.env]`.** Both can appear in image history. Git and download credentials do not apply to package installation. For compilation and index selection, see [package sources](build-and-lock.md#package-sources).

## Run build hooks

Nodes install in configuration order. For each node, reference [scripts](../../examples/build-hooks/) by a relative path under `--build-hooks-dir`. Pass the same directory to validate, render and build. Scripts remain in image layers, so keep secrets out of them.

| Hook | Runs |
| --- | --- |
| `pre_clone_hooks` | Before creating the Git target and cloning |
| `pre_install_hooks` | After checkout or local copy, before reading `requirements.txt` and running `install.py`. For Registry nodes, before Manager installation |
| `post_install_hooks` | After successful installation and checks |

Hooks run even when optional install files are absent. Bash runs `.sh` scripts and the application Python runs `.py` scripts. Hooks start in the ComfyUI directory. `install.py` starts in the node directory.

## Combine configuration files

cdh reads `-f` files left to right. Relative paths for files, nodes and secret files always start at the real parent directory of the **first** file.

| Setting | What a later layer does |
| --- | --- |
| Tables and single values | Merge tables recursively and replace individual values |
| Tags, hooks, arguments, public keys and other ordinary lists | Replace the entire list |
| System and Python packages | Append new entries and deduplicate equivalent requirements across layers |
| Nodes | Update in place by case-insensitive Registry ID, exact Git URL or local target directory |
| Files | Match normalized `target`. Merge fields for the same type or replace the entry if the type changes |
| Credentials | Replace a complete route by equivalent `match` or a complete source by secret name |

Omit a field to inherit it. Use `[]` to clear a list where an empty result is valid. For example, to replace a Python package version constraint, clear the list in one layer and add the desired packages in the next. Different active constraints for the same package can conflict.
