# 定制镜像

[English](configuration.md) | 简体中文

先将 [minimal.toml](../../examples/minimal.toml) 保存为 `cdh.toml`。把要试的改动写进另一个文件，就能保留原配置。字段默认值和更多写法见 [full.toml](../../examples/full.toml)。

## 添加自定义节点

每个节点选择一种来源。只使用可信的节点和脚本，安装程序会在构建时运行，可以读取该步骤获得的凭据。

| 来源 | 适用场景 | 必要设置 |
| --- | --- | --- |
| [Registry](https://registry.comfy.org/) | 已发布的节点 | 启用 Manager，填写节点 ID |
| Git | 指定分支、标签或提交 | 填写仓库 URL，可加 `ref` |
| 本地目录 | 自己开发的节点 | 填写 `source` 和唯一的 `target_dir` |

### 从 Registry 安装

最小示例关闭了 Manager。在 `cdh.toml` 旁新建 `node.toml`，启用 Manager 并添加节点。

```toml
[comfyui]
install_manager = true

[[comfyui.custom_nodes]]
type = "registry"
id = "comfyui-custom-scripts"
```

两条命令的文件顺序要一致。验证时只在本地检查合并后的配置，构建时才解析并安装节点。

```bash
cdh host validate -f cdh.toml -f node.toml
cdh host build -f cdh.toml -f node.toml -t my-comfy:dev --load
```

Manager 提供安装 Registry 节点所需的 `cm-cli`。若还想在运行时启用 Manager，把 `--enable-manager` 加入 `comfyui.extra_args`。另一个开关 `install_cli` 用来安装供你使用的 comfy-cli。两个开关省略时都默认为开启。

### 使用 Git 或本地源码

将 `node.toml` 的内容替换为下面**任一**示例，重新执行上面两条命令。这两种来源都可以独立于 Manager 和 comfy-cli 使用。

使用 Git 时，cdh 锁定解析出的提交，并递归检出子模块。私有仓库见[凭据配置](credentials.zh-CN.md)。

```toml
[[comfyui.custom_nodes]]
type = "git"
url = "https://github.com/pythongosssss/ComfyUI-Custom-Scripts.git"
ref = "main"
```

本地开发时，将节点目录放到 `cdh.toml` 旁。下面的配置把选中的内容复制到 `custom_nodes/my-node`。

```toml
[[comfyui.custom_nodes]]
type = "local"
source = "my-node"
target_dir = "my-node"
content_lock = true
```

只有节点根目录的 `.dockerignore` 会过滤本地源码。cdh 按 Docker SDK 规则匹配，保留该文件并将它计入内容锁定范围。没有规则时会复制整棵目录树，先检查隐藏文件和私密内容。Git 和本地节点应分别使用 `custom_nodes` 下不同的直接子目录。

## 添加模型和工作流

频繁更换的模型适合[在运行时挂载](runtime.zh-CN.md#保留模型和下载状态)。要随镜像分发文件，将下面内容保存为 `files.toml`，验证和构建时使用 `-f cdh.toml -f files.toml`。把 `artifacts` 放在**第一个**配置文件旁。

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

- **单个文件或 HTTP 地址**　填写相对于 ComfyUI 目录的完整目标文件名。[HTTP 下载](downloads.zh-CN.md)也会成为运行时默认设置，本地文件只在构建时复制。
- **目录**　目录中的内容直接放入 `target`，包括隐藏文件和空目录。用 `.` 表示 ComfyUI 根目录。此处的目录复制不应用 `.dockerignore`。镜像中的无关文件会保留，文件与目录冲突时构建失败。

来源使用真实路径，避开符号链接、目录联接和特殊文件。来源和构建目录要分开，各目标路径不能重叠。用 `/` 分隔路径，避免 `..`、反斜杠、末尾斜杠和控制字符。映射到镜像的路径中不能有名为 `.cdh-staging` 或以 `.wh.` 开头的成员。

文件在节点安装后写入。覆盖节点文件不会重新安装依赖。镜像内文件权限为 `0644`，目录为 `0755`。另见[本地文件复制与锁定](build-and-lock.zh-CN.md#本地文件)。

## 选择版本和软件包

在 `cdh.toml` 中指定 CUDA、PyTorch 和 ComfyUI 版本。ComfyUI 支持发布版本、版本约束、`latest`、`nightly` 或完整小写提交号。所选提交必须继承 v0.11.0 基线。若要更换 Python，请指定支持范围内的稳定版完整补丁版本号。

| 要添加的内容 | 字段 | 安装位置 |
| --- | --- | --- |
| 系统软件包 | `system.extra_packages` | 镜像系统环境 |
| ComfyUI 依赖 | `python.extra_packages` | 应用环境 `/opt/venv` |
| CUDA 专用包 | `pytorch.extra_packages` | 与 torch 一起解析，装入应用环境 |
| 独立命令行工具 | `python.uv_tools` | 隔离环境位于 `/opt/uv/tools`，命令位于 `/opt/uv/bin` |

Python 包可以写成 `numpy>=2,<3` 或 `name @ https://example.com/package.whl`，也支持可选依赖和环境条件。cdh 按镜像内的 Linux `amd64` 和 Python 版本判断条件，跳过不适用的条目。直接引用使用公开的 HTTP(S) 或基于 HTTP(S) 的 Git 地址。不支持本地路径、裸 URL、SSH、可编辑安装、安装器选项和依赖元数据的 `extra` 等条件。

**软件包 URL 和 `[system.env]` 中不要写令牌。** 两者都可能出现在镜像历史中。Git 和下载凭据不用于软件包安装。编译环境和索引选择见[软件源](build-and-lock.zh-CN.md#软件源)。

## 运行构建钩子

节点按配置顺序安装。为每个节点填写[脚本](../../examples/build-hooks/)相对于 `--build-hooks-dir` 的路径，验证、准备和构建时传入相同目录。脚本会保留在镜像层中，切勿写入机密。

| 钩子 | 执行时机 |
| --- | --- |
| `pre_clone_hooks` | 创建 Git 目标目录和克隆之前 |
| `pre_install_hooks` | 检出或复制完成后，读取 `requirements.txt` 和运行 `install.py` 之前。Registry 节点在 Manager 安装前执行 |
| `post_install_hooks` | 安装和检查成功后 |

即使节点没有可选安装文件，钩子也会执行。`.sh` 使用 Bash，`.py` 使用应用的 Python。钩子从 ComfyUI 目录运行，`install.py` 从节点目录运行。

## 合并配置文件

cdh 从左到右读取各个 `-f` 文件。本地文件、节点和凭据文件的相对路径，始终以**第一个**配置文件所在的真实目录为基准。

| 设置 | 后一层如何生效 |
| --- | --- |
| 表和单值 | 递归合并表，替换单个值 |
| 标签、钩子、参数、公钥等普通列表 | 整体替换 |
| 系统包与 Python 包 | 追加新条目，跨层去掉等价要求 |
| 节点 | 按忽略大小写的 Registry ID、精确 Git URL 或本地目标目录原位更新 |
| 文件 | 按规范化的 `target` 匹配。同类合并字段，改变类型则替换整项 |
| 凭据 | 按等价的 `match` 替换整条规则，按名称替换整个凭据来源 |

省略字段即可继承。用 `[]` 清空列表，最终结果仍须符合字段要求。例如要改掉已有的 Python 包版本限制，先用一层清空列表，再在下一层加入所需的包。直接追加同一个包的不同限制可能产生冲突。
