# 定制镜像

[English](configuration.md) | 简体中文

先将 [minimal.toml](../../examples/minimal.toml) 保存为 `cdh.toml`。把改动写进第二个文件，就能保留原配置。

可选字段和默认值见 [full.toml](../../examples/full.toml)。

## 添加自定义节点

**只安装可信的节点和脚本。** 它们能读取所在构建步骤获得的凭据。

每个节点选择一种来源。

| 来源 | 适用场景 | 必要设置 |
| --- | --- | --- |
| [Registry](https://registry.comfy.org/) | 已发布的节点 | 安装 Manager，填写节点 ID |
| Git | 指定分支、标签或提交 | 填写仓库 URL，可加 `ref` |
| 本地目录 | 自己开发的节点 | 填写 `source` 和唯一的 `target_dir` |

### 从 Registry 安装

使用最小示例构建镜像时，cdh 会安装 Manager。无需开启 Manager 界面就能添加 Registry 节点。在 `cdh.toml` 旁新建 `node.toml`，写入以下内容。

```toml
[[comfyui.custom_nodes]]
type = "registry"
id = "comfyui-custom-scripts"
```

先在本地验证合并后的配置。

```bash
cdh host validate -f cdh.toml -f node.toml
```

验证通过后，按相同的文件顺序构建镜像。这一步才会解析并安装节点。

```bash
cdh host build -f cdh.toml -f node.toml -t my-comfy:dev --load
```

**需要开启哪些选项？**

| 目的 | 设置 |
| --- | --- |
| 用 `cm-cli` 安装 Registry 节点 | 将 `install_manager` 设为 `true`（默认值） |
| 在界面中启用 Manager | 还需将 `--enable-manager` 加入 `comfyui.extra_args` |
| 安装独立的 comfy-cli 工具 | 将 `install_cli` 设为 `true`（默认值） |

### 使用 Git 或本地源码

Git 和本地节点都可以省去 Manager 和 comfy-cli。每个节点在 `custom_nodes` 下各占一个子目录。

用下面任一示例替换 `node.toml` 的内容，再执行上面的验证和构建命令。

#### Git

使用 Git 时，cdh 锁定解析出的提交，并递归检出子模块。私有仓库见[凭据配置](credentials.zh-CN.md)。

```toml
[[comfyui.custom_nodes]]
type = "git"
url = "https://github.com/pythongosssss/ComfyUI-Custom-Scripts.git"
ref = "main"
```

#### 本地目录

将 `my-node` 目录放在 `cdh.toml` 旁。cdh 会把选中的文件复制到 `custom_nodes/my-node`。

**构建前请检查私密文件。** 没有排除规则时，整个目录都会参与构建，包括隐藏文件。

```toml
[[comfyui.custom_nodes]]
type = "local"
source = "my-node"
target_dir = "my-node"
content_lock = true
```

- 只有节点根目录的 `.dockerignore` 生效，匹配方式与 Docker SDK 一致。
- 启用 `content_lock` 后，锁定范围包括选中的文件和 `.dockerignore` 本身。

## 添加模型和工作流

如果经常更换模型，建议[在运行时挂载](runtime.zh-CN.md#保留模型和下载状态)。

如果希望镜像自带模型和工作流，请在 `cdh.toml` 所在的目录中准备以下文件。

| 相对路径 | 存放内容 |
| --- | --- |
| `artifacts/model.safetensors` | 模型文件 |
| `artifacts/workflows/` | 要加入镜像的工作流文件 |
| `files.toml` | 下方的配置 |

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

验证和构建时都传入这两个配置文件。

```bash
cdh host validate -f cdh.toml -f files.toml
cdh host build -f cdh.toml -f files.toml -t my-comfy:dev --load
```

### 选择目标路径

所有目标路径都相对于 ComfyUI 目录。

| 来源 | `target` 填什么 | 写入时间 |
| --- | --- | --- |
| 本地文件 | 包含文件名的完整相对路径 | 仅构建时 |
| 本地目录 | 目标目录，`.` 表示 ComfyUI 根目录 | 仅构建时 |
| [HTTP 下载](downloads.zh-CN.md) | 包含文件名的完整相对路径 | 构建时下载，默认也在运行时检查 |

**构建前检查目录内容。** 通过 `[[files]]` 复制目录时，隐藏文件和空目录也会复制，`.dockerignore` 在这里不生效。

- 目录内容直接放进 `target`。无关文件会保留，文件和目录冲突时构建失败。
- cdh 先安装节点，再写入文件。覆盖节点文件不会重新安装依赖。
- 镜像中的文件权限为 `0644`，目录为 `0755`。另见[复制与锁定](build-and-lock.zh-CN.md#本地文件)。

### 检查路径

- 来源和构建目录要分开。使用真实文件和目录，避开符号链接、目录联接和特殊文件。
- 各目标路径不能重叠。
- 用 `/` 分隔路径，避免 `..`、反斜杠、末尾斜杠和控制字符。
- 如果映射到镜像的路径中有名为 `.cdh-staging` 或以 `.wh.` 开头的成员，请先重命名。

## 选择版本和软件包

在 `cdh.toml` 中指定 CUDA、PyTorch 和 ComfyUI 的版本。

- **CUDA 和 PyTorch** 的版本要匹配。选择已有的 NVIDIA 镜像标签，并确认 PyTorch 在对应的 CUDA 渠道提供 wheel。例如，CUDA `13.2.x` 对应 `cu132`。
- **ComfyUI** 支持发布版本、版本约束、`latest`、`nightly` 或完整小写提交号。所选提交必须继承 v0.11.0 基线。
- **Python** 版本可省略。若要更换，请指定支持范围内的稳定版本，含补丁号。

使用 `latest` 时，cdh 在首次构建时选择最新的 ComfyUI 正式版。后续构建默认复用锁定的版本。要更新浮动选择，请使用 [`--upgrade-lock`](build-and-lock.zh-CN.md#复用或更新锁文件)。

### 软件包写在哪个字段

| 要添加的内容 | 字段 | 安装位置 |
| --- | --- | --- |
| 系统软件包 | `system.extra_packages` | 镜像系统环境 |
| ComfyUI 依赖 | `python.extra_packages` | 应用环境 `/opt/venv` |
| CUDA 专用包 | `pytorch.extra_packages` | 与 torch 一起解析，装入应用环境 |
| 独立命令行工具 | `python.uv_tools` | 隔离环境位于 `/opt/uv/tools`，命令位于 `/opt/uv/bin` |

### Python 包的写法

| 来源 | 示例 |
| --- | --- |
| 软件包索引 | `numpy>=2,<3` |
| 公开 HTTP(S) 地址或基于 HTTP(S) 的 Git 地址 | `name @ https://example.com/package.whl` |

**不要把令牌写入软件包 URL 或 `[system.env]`。** 两者都可能出现在镜像历史中。

软件包安装不会使用 Git 或下载凭据。

- 支持可选依赖和环境条件。cdh 按镜像内的 Linux `amd64` 和 Python 版本判断条件，跳过不适用的条目。
- 必须写包名。不支持裸 URL、本地路径、SSH 来源或可编辑安装。
- 不要填写安装器选项或依赖元数据的 `extra` 等条件。

编译环境和索引选择见[软件源](build-and-lock.zh-CN.md#软件源)。

## 运行构建钩子

**切勿把机密写进[钩子脚本](../../examples/build-hooks/)。** 脚本源码会保留在镜像层中。

1. 填写脚本相对于 `--build-hooks-dir` 的路径。
2. [验证、准备和构建](build-and-lock.zh-CN.md#加入钩子)时传入相同目录。

节点按配置顺序安装。每个节点分别执行自己的钩子。

| 钩子 | 执行时机 |
| --- | --- |
| `pre_clone_hooks` | 创建 Git 目标目录和克隆之前 |
| `pre_install_hooks` | 检出或复制完成后，读取 `requirements.txt` 和运行 `install.py` 之前。Registry 节点在 Manager 安装前执行 |
| `post_install_hooks` | 安装和检查成功后 |

即使节点没有可选安装文件，钩子也会执行。

- `.sh` 钩子使用 Bash，`.py` 钩子使用应用的 Python。
- 钩子从 ComfyUI 目录运行，`install.py` 从节点目录运行。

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

省略字段即可继承。用 `[]` 清空列表，最终结果仍须符合字段要求。

**想替换 Python 包的版本限制？** 直接追加新限制可能与旧限制冲突。

1. 用单独一层清空包列表。
2. 在下一层写入需要的包。
