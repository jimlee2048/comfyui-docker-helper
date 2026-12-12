# 构建和锁定镜像

[English](build-and-lock.md) | 简体中文

[首次构建](../../README.zh-CN.md#快速开始)直接运行 `cdh host build` 即可。它先准备 Docker 所需的文件目录（**构建上下文**），再调用 Buildx。需要检查、比较或移动这个目录时，才需要单独运行 `render`。

```text
cdh.toml → cdh host build → .cdh/build/current/ → Buildx → my-comfy:dev
                             ├─ config.lock.toml
                             └─ Dockerfile
```

默认目录相对于执行命令时的工作目录。里面的 `config.lock.toml` 记录已经解析的输入，供后续构建复用。若要使用 `--locked`，请保留整个目录。独立的配置可以分别指定不同的 `--context-dir`。

## 复用或更新锁文件

`host render` 支持下表全部模式。`host build` 支持默认、`--locked` 和 `--upgrade-lock`。检查和预览使用 `render`。

| 需求 | 模式 | 结果 |
| --- | --- | --- |
| 修改配置后构建 | 默认 | 复用未变的锁定输入，解析新增或变更输入，移除已删除项，写入锁文件和构建目录 |
| 严格使用已准备且匹配的目录 | `--locked` | 要求锁定输入和目录匹配，不写入，也不向外部来源重新解析。`host build` 随后仍调用 Buildx |
| 更新浮动选择 | `--upgrade-lock` | 重新解析浮动选择，保留未变的精确选择，写入更新后的锁文件和目录 |
| 检查现有目录是否匹配 | `--check` | 按默认策略解析，比较完整预期结构和本地文件内容。不写入、不构建 |
| 预览准备结果 | `--dry-run` | 检查输入并输出计划和发布选项。不写入、不构建 |

例如，常规构建完成后，检查默认目录，再按原有锁定结果构建。

```bash
cdh host render -f cdh.toml -o .cdh/build/current --check
cdh host build -f cdh.toml -t my-comfy:dev --load --locked
```

- `--check` 会比较本地文件内容，即使未锁定。`--locked` 检查结构，仅对选择锁定的内容验证摘要。
- 检查和预览可能联网或使用 Docker 解析缺少的输入。`--locked` 让解析阶段保持离线，后续 Buildx 仍可能下载依赖。
- `--locked` 和 `--upgrade-lock` 不能同时使用，都可以配合 `--dry-run`。`--check` 单独使用。如果 cdh 提示锁文件无效，删除该锁文件再重新生成。

### 锁文件保留什么

锁文件记录所选的直接输入，例如解析后的版本、Git 提交和选择锁定的本地内容。直接软件包 URL 会被视为浮动来源，`--upgrade-lock` 会重新解析，即使 URL 文本中包含版本或提交号。对这类 URL 锁定的是要求及解析出的顶层包版本，不是下载内容或实际获取的 VCS 提交。

间接依赖、钩子、安装器和部署修改可能使同一锁文件产生不同结果。最终 `/opt/cdh/build/manifest.json` 记录构建后执行的检查。

## 发布镜像

登录镜像仓库并替换示例地址。`--push` 用于推送，`--load` 用于载入本地 Docker。

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push
```

`-t` 列表整体替换 `[build].tags`。标签部分可使用以下表达式。

| 表达式 | 值 |
| --- | --- |
| `${{ comfyui.release }}` | 不带 `v` 的所选正式版本。选择 nightly 或直接提交时失败 |
| `${{ comfyui.commit }}` | 完整提交号 |
| `${{ comfyui.commit.prefix(n) }}` | 提交号前 12–40 个字符 |

不带标签的镜像名表示 `latest`，解析后的发布目标必须唯一。仅更改标签或加载/推送方式不会改变镜像内容或使已准备的目录失效。多标签推送不是事务操作，部分失败后应检查仓库状态。

### 共享构建缓存

用 `--cache-from` 和 `--cache-to` 接入构建器支持的缓存后端。

```bash
cdh host build -f cdh.toml -t registry.example.com/my-comfy:dev --push \
  --cache-from "type=registry,ref=registry.example.com/cache/my-comfy:build" \
  --cache-to "type=registry,ref=registry.example.com/cache/my-comfy:build,mode=max"
```

两个选项可单独使用。通过 Docker 或缓存后端的机制认证，不要把凭据嵌入选项值。缓存后端兼容性由 Docker 决定。

## 直接构建已准备的目录

如果保留了 `host build` 生成的目录，跳过下面的 `render` 命令，直接复制该目录即可。

在源机器上用 `render` 准备目录。将**整个目录**连同隐藏文件复制到构建机。限制目录和缓存的访问权限，其中可能含有本地文件和脚本。

```bash
cdh host render -f cdh.toml -o .cdh/build/current
```

`--overwrite` 只替换有效的 cdh 构建目录。cdh 会先准备完整替代内容，但替换过程中若被中断，输出目录可能暂时不存在，旧目录则留在旁边的备份位置。若诊断报告保留了备份，应先保留它用于恢复，再重试。

对于公开来源，在构建机上进入 `.cdh` 所在目录后执行下列命令。本地来源发生变化时，需要重新准备并复制目录。

```bash
docker buildx build --load -t my-comfy:dev .cdh/build/current
```

私有来源建议[通过 cdh 提供凭据](credentials.zh-CN.md)。直接调用 Buildx 时，需要自己提供并清理 Dockerfile 中声明的挂载。例如，Git 规则引用 `github_pat` 时执行下列命令。

```bash
docker buildx build \
  --secret "type=env,id=cdh-git-credential-github_pat,env=CDH_GITHUB_PAT" \
  --load -t my-comfy:dev .cdh/build/current
```

下载规则使用名为 `cdh-downloader-credential-<name>` 的文件挂载。不要把令牌作为构建参数，也不要放进构建目录。SSH 需要 `--ssh default` 和相应信任文件，例如在 POSIX shell 中添加 `--secret "type=file,id=cdh-ssh-known-hosts-user,src=$HOME/.ssh/known_hosts"`。其他受支持的挂载 ID 见 Dockerfile。来源不存在的信任文件挂载应省略。SSH 和 HTTPS 输入可以同时使用。

## 构建环境

- Docker Engine 需要运行 Linux `amd64` 容器来解析输入。ARM 主机需要模拟支持或 amd64 端点。只切换到远程 Buildx 构建器不会改变 Engine。
- Buildx 需要能构建 Linux `amd64` 镜像。Windows 可用 Linux 容器模式的 Docker Desktop 或等效端点。使用 Git 来源时安装 Git for Windows。

### 输出和详细度

详细度选项放在 `host` 之前，例如 `cdh -v host validate -f cdh.toml`。

| 选项 | 效果 |
| --- | --- |
| 默认 | 必要的进度和结果。非交互验证成功时可能没有输出 |
| `-q` | 隐藏 cdh 提示信息，保留警告、错误及显式请求的数据 |
| `-v` / `-vv` | 增加操作详情 / 调试详情 |

安静和详细模式不能同时使用。结果与 BuildKit 输出写入 stdout，cdh 进度与诊断写入 stderr。重定向后使用纯文本。安静模式不会隐藏 BuildKit 或子进程输出。

## 本地文件

本地来源及祖先目录都应使用真实路径，符号链接、junction 和特殊文件会被拒绝。macOS 上使用 `/private/tmp`、`/private/var`，避免通常为符号链接的别名。不要让不可信进程在 cdh 读取期间修改所选输入。

通常保持 `[cdh].local_file_mode = "auto"` 即可。只有需要指定复制方式时才修改。此设置适用于本地文件、目录内容和本地自定义节点。

| 模式 | 什么时候使用 | 无法快速克隆时 |
| --- | --- | --- |
| `auto`（默认） | 日常构建：优先尝试写时复制克隆 | 改用普通复制 |
| `clone` | 必须使用写时复制克隆 | 报错，不发布构建目录 |
| `copy` | 始终复制文件内容 | 不尝试克隆 |

准备好的副本独立于来源。克隆可以节省磁盘空间，Docker 仍需读取文件并把数据传到远程构建器。macOS 克隆保留扩展属性。跨卷或来源带有禁止修改、仅允许追加标记时，`auto` 使用普通复制。权限、存储或 I/O 错误会中止操作。

### 内容检查

| 选择 | 读取和检查内容 |
| --- | --- |
| `content_lock = false`（默认） | 准备时检查结构，不计算源文件摘要。后续复制、比较或 Docker 使用仍需读取内容 |
| `content_lock = true` | 完整读取所选内容并计算摘要，准备目录时校验，并在最终镜像中校验构建文件内容 |
| `--check` | 流式比较来源与构建目录的字节，包括未锁定文件 |

计算摘要和比较内容时会分块读取完整文件。未锁定的输入可能直到复制、比较或 Docker 使用时才出现读取错误。预览和快速克隆可以在这些读取发生前完成。

本地节点的摘要覆盖安装前选中的源码和根目录 `.dockerignore`。脚本可以修改安装后的文件。见[本地节点](configuration.zh-CN.md#使用-git-或本地源码)。

## 加入钩子

构建钩子没有隐式来源目录，验证、准备目录和构建时应传入同一个根目录。

```bash
cdh host validate -f cdh.toml --build-hooks-dir build-hooks
cdh host build -f cdh.toml -t my-comfy:dev --load --build-hooks-dir build-hooks
```

要加入[运行时钩子](runtime.zh-CN.md#运行时钩子与启动顺序)，只给 `render` 和 `build` 添加 `--runtime-hooks-dir runtime-hooks`。各步骤的 `-f` 文件顺序保持一致。

## 软件源

普通软件包和通用间接依赖使用 `[python].index_url`。PyTorch 组中来自索引的包使用 CUDA 对应的 PyTorch 索引，不回退到普通索引。允许的非核心直接来源保留原地址。受保护的基础包不能用这种方式替换。

对于直接来源，cdh 检查安装后的包名和版本。需要复现构建时，请参阅[锁文件的范围](#锁文件保留什么)。

选择包含所需编译器、头文件和库的基础镜像。提供编译器设置不会安装缺少的开发工具。

软件包编译会使用基础镜像和 `[system.env]` 中受支持的代理和工具链设置。软件源通过 Python 和 PyTorch 专用字段配置，解释器路径和依赖约束由 cdh 管理。各工具提供的命令名不能冲突。
