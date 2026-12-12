# 构建和锁定镜像

[English](build-and-lock.md) | 简体中文

[首次构建](../../README.zh-CN.md#快速开始)时，直接运行 `cdh host build`。它先准备 Docker 所需的文件目录（**构建上下文**），再调用 Buildx。

```mermaid
flowchart LR
    config["cdh.toml"] -->|准备构建上下文| context[".cdh/build/current/"]
    context -->|Buildx| image["my-comfy:dev"]
```

如果想先检查、比较或移动构建目录，可以运行 `cdh host render`。这条命令只执行图中的第一步。

默认构建目录 `.cdh/build/current/` 位于当前工作目录下。其中有两个值得关注的文件。

- `Dockerfile` 包含 Buildx 构建镜像时执行的指令。
- `config.lock.toml` 记录本次构建选定的输入。

要用 `--locked` 重建，请保留**整个目录**。维护多份独立配置时，可以用 `--context-dir` 分别指定构建目录。

## 复用或更新锁文件

`host build` 和 `host render` 都支持前三种模式。检查和预览请用 `host render`。

| 需求 | 模式 | 结果 |
| --- | --- | --- |
| 修改配置后构建 | 默认 | 复用未变的锁定输入，解析新增或变更输入，移除已删除项，写入锁文件和构建目录 |
| 原样复用构建目录 | `--locked` | 不匹配时失败，保留原目录和锁文件 |
| 更新浮动选择 | `--upgrade-lock` | 重新解析浮动选择，保留未变的精确选择，写入更新后的锁文件和目录 |
| 检查现有目录是否匹配 | `--check` | 按默认策略解析，比较完整预期结构和本地文件内容。不写入、不构建 |
| 预览准备结果 | `--dry-run` | 检查输入并输出计划和发布选项。不写入、不构建 |

### 检查已有目录

```bash
cdh host render -f cdh.toml -o .cdh/build/current --check
```

`--check` 会比较所有本地文件的内容，包括未锁定的文件。请单独使用此模式。

检查和预览时，cdh 可能需要联网或使用 Docker 解析缺少的输入。

### 按锁文件重建

```bash
cdh host build -f cdh.toml -t my-comfy:dev --load --locked
```

- `--locked` 检查目录结构，仅对选择锁定的内容验证摘要。
- 解析输入时无需联网。后续 Buildx 构建仍可能下载依赖。

预览时，可将 `render --dry-run` 与 `--locked` 或 `--upgrade-lock` 之一搭配使用。两种锁定模式互斥。

若 cdh 提示锁文件无效，请删除该锁文件并重新生成。

### 锁文件保留什么

锁文件记录直接输入，例如解析后的版本、Git 提交和选择锁定的本地内容。

**直接用 URL 安装软件包**时，有两点需要注意。

- 锁文件只记录安装要求和解析出的顶层包版本，无法验证下载文件的内容或实际获取的 VCS 提交。
- 即使 URL 中包含版本或提交号，`--upgrade-lock` 也会重新解析该地址。

间接依赖、钩子、安装器和部署修改可能使同一锁文件产生不同结果。最终 `/opt/cdh/build/manifest.json` 记录构建后执行的检查。

## 发布镜像

本地使用时选 `--load`。要用 `--push` 发布镜像，请先登录镜像仓库，再替换下方示例地址。

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push
```

`-t` 列表整体替换 `[build].tags`。标签部分可使用以下表达式。

| 表达式 | 值 |
| --- | --- |
| `${{ comfyui.release }}` | 不带 `v` 的所选正式版本。选择 nightly 或直接提交时失败 |
| `${{ comfyui.commit }}` | 完整提交号 |
| `${{ comfyui.commit.prefix(n) }}` | 提交号前 12–40 个字符 |

- 省略标签时默认使用 `latest`。解析后的发布目标必须唯一。
- 更改标签或切换 `--load` 和 `--push` 后，镜像内容不变，原目录仍可复用。
- 推送多个标签时，如果中途失败，请到仓库确认哪些标签已发布。

### 共享构建缓存

用 `--cache-from` 和 `--cache-to` 接入构建器支持的缓存后端。

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push \
  --cache-from "type=registry,ref=registry.example.com/cache/my-comfy:build" \
  --cache-to "type=registry,ref=registry.example.com/cache/my-comfy:build,mode=max"
```

这两个选项可以单独使用。可用的缓存后端取决于 Docker 构建器。

请通过 Docker 或缓存后端认证，避免在选项值中写入凭据。

## 直接构建已准备的目录

### 在源机器上准备目录

如果保留了 `host build` 生成的目录，可以跳过这条命令。

```bash
cdh host render -f cdh.toml -o .cdh/build/current
```

`--overwrite` 只替换有效的 cdh 构建目录。cdh 会先准备好新目录，再切换目录。

如果切换中断，输出目录可能暂时不存在。请先保留错误信息中提到的同级备份目录，以便恢复，再重试。

### 复制目录并构建

1. 把**整个目录**连同隐藏文件复制到构建机。
2. 限制目录和缓存的访问权限，两者都可能包含本地文件和脚本。
3. 如果所有来源均公开，请在构建机上进入 `.cdh` 所在的目录，执行下面的命令。

如果本地来源有变动，构建前需要重新生成并复制目录。

```bash
docker buildx build --load -t my-comfy:dev .cdh/build/current
```

### 直接向 Buildx 提供凭据

私有来源建议[通过 cdh 提供凭据](credentials.zh-CN.md)。直接调用 Buildx 时，需要自己提供并清理生成的 Dockerfile 中声明的挂载。

**通过 HTTPS 访问 Git** 时，可以像下面这样从环境变量读取 `github_pat`。

```bash
docker buildx build \
  --secret "type=env,id=cdh-git-credential-github_pat,env=CDH_GITHUB_PAT" \
  --load -t my-comfy:dev .cdh/build/current
```

**下载文件**时，使用名为 `cdh-downloader-credential-<name>` 的文件挂载。不要把令牌写进构建参数或构建目录。

**通过 SSH 访问 Git** 时，可以同时使用 HTTPS 来源。请在构建命令中加入以下选项。

- 用 `--ssh default` 转发默认代理。
- 用 `--secret` 提供所需的信任文件。挂载 ID 见 Dockerfile，跳过本机不存在的文件。

例如，在 POSIX shell 中，可用下面的选项挂载用户的 known-hosts 文件。

```text
--secret "type=file,id=cdh-ssh-known-hosts-user,src=$HOME/.ssh/known_hosts"
```

## 构建环境

解析输入需要 Docker Engine 能运行 Linux `amd64` 容器。构建时需要 Buildx 能生成 Linux `amd64` 镜像。

- **ARM** 主机需要模拟支持或 amd64 的 Engine 端点。只切换远程 Buildx 构建器不会改变 Engine。
- **Windows** 上使用 Linux 容器模式的 Docker Desktop 或等效端点。使用 Git 来源时还需安装 Git for Windows。

### 输出和详细度

详细度选项放在 `host` 之前，例如 `cdh -v host validate -f cdh.toml`。

| 选项 | 效果 |
| --- | --- |
| 默认 | 必要的进度和结果。非交互验证成功时可能没有输出 |
| `-q` | 隐藏 cdh 提示信息，保留警告、错误及显式请求的数据 |
| `-v` / `-vv` | 增加操作详情 / 调试详情 |

安静和详细模式只能选一种。安静模式仍会显示 BuildKit 和子进程的输出。

- **stdout** 输出结果和 BuildKit 消息
- **stderr** 输出 cdh 进度和诊断信息

重定向后输出为纯文本。

## 本地文件

- 本地来源及上级目录都要使用真实路径。cdh 会拒绝符号链接、目录联接点和特殊文件。
- 在 macOS 上，使用 `/private/tmp` 和 `/private/var` 避开符号链接。
- 避免不可信进程在 cdh 读取期间修改这些文件。

### 选择复制方式

通常保留默认的 `[cdh].local_file_mode = "auto"` 即可。它适用于本地文件、目录内容和本地自定义节点。

| 模式 | 什么时候使用 | 无法快速克隆时 |
| --- | --- | --- |
| `auto`（默认） | 日常构建：优先尝试写时复制克隆 | 改用普通复制 |
| `clone` | 必须使用写时复制克隆 | 报错，不发布构建目录 |
| `copy` | 始终复制文件内容 | 不尝试克隆 |

准备好的副本独立于来源。克隆可以节省本地磁盘空间，Docker 仍需读取文件并把数据传到远程构建器。

- macOS 上的克隆会保留扩展属性。
- 跨卷复制或来源带有禁止修改、仅允许追加标记时，`auto` 使用普通复制。
- 权限、存储或 I/O 错误会中止操作。

### 内容检查

| 选择 | 读取和检查内容 |
| --- | --- |
| `content_lock = false`（默认） | 准备时检查结构，不计算源文件摘要。后续复制、比较或 Docker 使用仍需读取内容 |
| `content_lock = true` | 完整读取所选内容并计算摘要，准备目录时校验，并在最终镜像中校验构建文件内容 |
| `--check` | 流式比较来源与构建目录的字节，包括未锁定文件 |

计算摘要和比较内容时会分块读取完整文件。对于未锁定的文件，即使预览或快速克隆成功，后续复制、比较或 Docker 读取时仍可能报错。

[本地节点](configuration.zh-CN.md#使用-git-或本地源码)的摘要覆盖安装前选中的源码和根目录 `.dockerignore`。脚本仍可修改安装后的文件。

## 加入钩子

构建钩子没有隐式来源目录，验证、准备目录和构建时应传入同一个根目录。

```bash
cdh host validate -f cdh.toml --build-hooks-dir build-hooks
cdh host build -f cdh.toml -t my-comfy:dev --load --build-hooks-dir build-hooks
```

要加入[运行时钩子](runtime.zh-CN.md#运行时钩子与启动顺序)，只给 `render` 和 `build` 添加 `--runtime-hooks-dir runtime-hooks`。各步骤的 `-f` 文件顺序保持一致。

## 软件源

| 软件包 | 来源 |
| --- | --- |
| 普通软件包和通用间接依赖 | `[python].index_url` |
| 从索引安装的 PyTorch 组软件包 | 只使用 CUDA 对应的 PyTorch 索引 |
| 允许直接指定来源的软件包 | 使用指定的地址，受保护的基础包不能这样替换 |

对于直接来源，cdh 检查安装后的包名和版本。需要复现构建时，请参阅[锁文件的范围](#锁文件保留什么)。

选择包含所需编译器、头文件和库的基础镜像。提供编译器设置不会安装缺少的开发工具。

- 编译时会使用基础镜像和 `[system.env]` 中受支持的代理及工具链设置。
- 通过 Python 和 PyTorch 专用字段配置软件源。解释器路径和依赖约束由 cdh 管理。
- 确保不同工具提供的命令名互不冲突。
