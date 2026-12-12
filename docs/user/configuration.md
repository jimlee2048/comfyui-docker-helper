# Customize an image

English | [简体中文](configuration.zh-CN.md)

Save [minimal.toml](../../examples/minimal.toml) as `cdh.toml`. Try changes in a second file so you can keep the original configuration.

For defaults and optional fields, see [full.toml](../../examples/full.toml).

## Add a custom node

**Install only trusted nodes and scripts.** They can read credentials available to their build step.

Choose one source per node.

| Source | Use it for | Required setting |
| --- | --- | --- |
| [Registry](https://registry.comfy.org/) | Published nodes | Install Manager and give the node ID |
| Git | A branch, tag or commit | Repository URL, optionally a `ref` |
| Local directory | Your own source tree | `source` and a unique `target_dir` |

### Install from the Registry

The minimal example installs Manager. You can add a Registry node without enabling the Manager UI. Save this as `node.toml` next to `cdh.toml`.

```toml
[[comfyui.custom_nodes]]
type = "registry"
id = "comfyui-custom-scripts"
```

Validate the combined configuration locally.

```bash
cdh host validate -f cdh.toml -f node.toml
```

To resolve and install the node, build with the same files in the same order.

```bash
cdh host build -f cdh.toml -f node.toml -t my-comfy:dev --load
```

**Which Manager settings do I need?**

| Goal | Setting |
| --- | --- |
| Install Registry nodes with `cm-cli` | Set `install_manager = true` (the default) |
| Enable Manager in the UI | Also add `--enable-manager` to `comfyui.extra_args` |
| Install the separate comfy-cli tool | Set `install_cli = true` (the default) |

### Use Git or local source

For Git and local nodes, Manager and comfy-cli are optional. Use a different subdirectory of `custom_nodes` for each node.

Replace `node.toml` with one example below and repeat the validation and build commands above.

#### Git

For Git, cdh locks the resolved commit and checks it out with recursive submodules. For access to private repositories, see [credentials](credentials.md).

```toml
[[comfyui.custom_nodes]]
type = "git"
url = "https://github.com/pythongosssss/ComfyUI-Custom-Scripts.git"
ref = "main"
```

#### Local directory

Place `my-node` next to `cdh.toml`. cdh copies the selected files to `custom_nodes/my-node`.

**Check for private files first.** Without ignore rules, the entire directory goes into the build, including hidden files.

```toml
[[comfyui.custom_nodes]]
type = "local"
source = "my-node"
target_dir = "my-node"
content_lock = true
```

- Only the node's root `.dockerignore` filters files. cdh uses Docker SDK matching.
- With `content_lock = true`, cdh locks the selected files and the rule file itself.

## Add models and workflows

If you change models often, [mount them at runtime](runtime.md#keep-models-and-download-state).

To include a model and workflows in the image, prepare these paths relative to the directory containing `cdh.toml`.

| Path | What to put there |
| --- | --- |
| `artifacts/model.safetensors` | Your model file |
| `artifacts/workflows/` | The workflow files to include |
| `files.toml` | The configuration below |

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

Validate and build with the same two layers.

```bash
cdh host validate -f cdh.toml -f files.toml
cdh host build -f cdh.toml -f files.toml -t my-comfy:dev --load
```

### Choose a destination

All targets are relative to the ComfyUI directory.

| Source | What to put in `target` | When files arrive |
| --- | --- | --- |
| Local file | Full destination filename | Build only |
| Local directory | Destination directory, or `.` for the ComfyUI root | Build only |
| [HTTP download](downloads.md) | Full destination filename | Build and runtime by default |

**Check directory contents before building.** A `[[files]]` directory includes hidden files and empty directories. It ignores `.dockerignore` rules.

- Contents go directly under `target`, preserving unrelated files. A file/directory conflict fails the build.
- cdh writes files after installing nodes. Replacing node files does not reinstall dependencies.
- Image files use `0644` and directories use `0755`. See [copying and locking](build-and-lock.md#local-files).

### Check paths

- Keep sources separate from the build directory. Use real files and directories without symlinks, junctions or special files.
- Give each target a separate path. Targets cannot overlap.
- Use `/` between components. Avoid `..`, backslashes, trailing slashes and control characters.
- Rename any mapped component called `.cdh-staging` or starting with `.wh.`.

## Choose versions and packages

Set CUDA, PyTorch and ComfyUI versions in `cdh.toml`.

- **CUDA and PyTorch** must match. Choose an existing NVIDIA image tag and a PyTorch release that provides wheels for that CUDA channel. For example, CUDA `13.2.x` selects `cu132`.
- **ComfyUI** accepts a release, a version constraint, `latest`, `nightly` or a full lowercase commit. The selected commit must descend from v0.11.0.
- **Python** is optional. To override the default, specify an exact supported stable patch version.

With `latest`, cdh selects the latest stable ComfyUI release on the first build. Subsequent builds reuse the locked version by default. Use [`--upgrade-lock`](build-and-lock.md#reuse-or-update-a-lock) to refresh moving selections.

### Where to add packages

| Add | Field | Where it goes |
| --- | --- | --- |
| OS packages | `system.extra_packages` | Image system packages |
| ComfyUI dependencies | `python.extra_packages` | Application environment at `/opt/venv` |
| CUDA-specific packages | `pytorch.extra_packages` | Application environment, resolved with torch |
| Standalone commands | `python.uv_tools` | Isolated environments under `/opt/uv/tools`, commands in `/opt/uv/bin` |

### Python requirements

| Source | Example |
| --- | --- |
| Package index | `numpy>=2,<3` |
| Public HTTP(S) or Git over HTTP(S) | `name @ https://example.com/package.whl` |

**Keep tokens out of package URLs and `[system.env]`.** Both can appear in image history.

Git and download credentials do not apply to package installation.

- Extras and environment markers are supported. cdh evaluates markers against the image's Linux `amd64` Python and skips inactive entries.
- Use named requirements. Bare URLs, local paths, SSH sources and editable installs are unsupported.
- Leave out installer options and metadata-dependent markers such as `extra`.

For compilation and index selection, see [package sources](build-and-lock.md#package-sources).

## Run build hooks

**Keep secrets out of [hook scripts](../../examples/build-hooks/).** Their source remains in image layers.

1. Reference each script relative to `--build-hooks-dir`.
2. Pass the same directory to [validate, render and build](build-and-lock.md#include-hooks).

Nodes install in configuration order. Each node runs its own hooks.

| Hook | Runs |
| --- | --- |
| `pre_clone_hooks` | Before creating the Git target and cloning |
| `pre_install_hooks` | After checkout or local copy, before reading `requirements.txt` and running `install.py`. For Registry nodes, before Manager installation |
| `post_install_hooks` | After successful installation and checks |

Hooks run even if the node has no optional install files.

- Bash runs `.sh` hooks. The application Python runs `.py` hooks.
- Hooks start in the ComfyUI directory. `install.py` starts in the node directory.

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

Omit a field to inherit it. Use `[]` to clear a list where an empty result is valid.

**Replacing a Python package version?** Appending a new constraint can conflict with the old one.

1. Clear the package list in a separate layer.
2. Add the packages you want in the next layer.
